"""Local REST API for managing inventory and running StockPilot analysis.

Run with: stockpilot-api
The API is intended for local development and is not authenticated.
Do not expose it to an untrusted network.
"""

from __future__ import annotations

from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
import os
import sqlite3
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .analyzer import analyze_inventory
from .models import Product


DATABASE_PATH = Path(os.getenv("STOCKPILOT_DB", "stockpilot.db"))


@contextmanager
def connect():
    """Yield a configured connection and always close it after the transaction."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    """Create the persistent tables if they do not already exist."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                sku TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                current_stock INTEGER NOT NULL CHECK (current_stock >= 0),
                lead_time_days INTEGER NOT NULL CHECK (lead_time_days >= 1),
                target_cover_days INTEGER NOT NULL CHECK (target_cover_days >= 1),
                service_level_z REAL NOT NULL CHECK (service_level_z >= 0),
                unit_cost REAL NOT NULL CHECK (unit_cost >= 0)
            );
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT NOT NULL REFERENCES products(sku) ON DELETE CASCADE,
                sale_date TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity >= 0)
            );
            CREATE INDEX IF NOT EXISTS idx_sales_sku_date
                ON sales(sku, sale_date);
            """
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="StockPilot API",
    version="1.1.0",
    description="Local inventory records, demand analysis, and replenishment recommendations.",
    lifespan=lifespan,
)


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    """Serve the browser dashboard."""
    return FileResponse(Path(__file__).parent / "static" / "index.html")


class ProductInput(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    current_stock: int = Field(ge=0)
    lead_time_days: int = Field(ge=1)
    target_cover_days: int = Field(ge=1)
    service_level_z: float = Field(default=1.65, ge=0)
    unit_cost: float = Field(default=0, ge=0)


class SaleInput(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    quantity: int = Field(ge=0)


def product_from_row(row: sqlite3.Row) -> Product:
    return Product(
        sku=row["sku"],
        name=row["name"],
        current_stock=row["current_stock"],
        lead_time_days=row["lead_time_days"],
        target_cover_days=row["target_cover_days"],
        service_level_z=row["service_level_z"],
        unit_cost=row["unit_cost"],
    )


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "StockPilot API"}


@app.post("/products", status_code=status.HTTP_201_CREATED, tags=["products"])
def create_product(payload: ProductInput) -> dict:
    try:
        with connect() as db:
            db.execute(
                """INSERT INTO products
                (sku, name, current_stock, lead_time_days, target_cover_days,
                 service_level_z, unit_cost) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    payload.sku.strip(), payload.name.strip(), payload.current_stock,
                    payload.lead_time_days, payload.target_cover_days,
                    payload.service_level_z, payload.unit_cost,
                ),
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="SKU already exists or product data is invalid") from exc
    return {"message": "Product created", "sku": payload.sku.strip()}


@app.get("/products", tags=["products"])
def list_products() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM products ORDER BY sku").fetchall()
    return [dict(row) for row in rows]


@app.post("/sales", status_code=status.HTTP_201_CREATED, tags=["sales"])
def record_sale(payload: SaleInput) -> dict:
    from datetime import date

    try:
        date.fromisoformat(payload.date)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="date must be a valid YYYY-MM-DD date") from exc

    with connect() as db:
        exists = db.execute("SELECT 1 FROM products WHERE sku = ?", (payload.sku,)).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="Product SKU not found")
        db.execute(
            "INSERT INTO sales (sku, sale_date, quantity) VALUES (?, ?, ?)",
            (payload.sku, payload.date, payload.quantity),
        )
    return {"message": "Sale recorded", "sku": payload.sku, "quantity": payload.quantity}


@app.get("/sales", tags=["sales"])
def list_sales(
    sku: Annotated[str | None, Query(min_length=1)] = None,
) -> list[dict]:
    with connect() as db:
        if sku:
            rows = db.execute(
                "SELECT id, sku, sale_date AS date, quantity FROM sales WHERE sku = ? ORDER BY sale_date, id",
                (sku,),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT id, sku, sale_date AS date, quantity FROM sales ORDER BY sale_date, id"
            ).fetchall()
    return [dict(row) for row in rows]


@app.get("/inventory/analysis", tags=["analysis"])
def inventory_analysis(window: Annotated[int, Query(ge=1, le=365)] = 7) -> list[dict]:
    with connect() as db:
        product_rows = db.execute("SELECT * FROM products ORDER BY sku").fetchall()
        sales_rows = db.execute(
            "SELECT sku, sale_date AS date, quantity FROM sales ORDER BY sale_date"
        ).fetchall()

    products = [product_from_row(row) for row in product_rows]
    sales = [dict(row) for row in sales_rows]
    results = analyze_inventory(products, sales, window)
    return [result.__dict__ for result in results]


@app.delete("/products/{sku}", tags=["products"])
def delete_product(sku: str) -> dict:
    with connect() as db:
        cursor = db.execute("DELETE FROM products WHERE sku = ?", (sku,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product SKU not found")
    return {"message": "Product and its sales history deleted", "sku": sku}


def run() -> None:
    """Start the local development server."""
    import uvicorn

    uvicorn.run("stockpilot.api:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    run()
