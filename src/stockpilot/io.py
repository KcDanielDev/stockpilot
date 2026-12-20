"""CSV input/output helpers."""
import csv
from pathlib import Path

from .models import InventoryResult, Product


def load_products(path: str | Path) -> list[Product]:
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return [Product(row["sku"].strip(), row["name"].strip(), int(row["current_stock"]),
            int(row["lead_time_days"]), int(row["target_cover_days"]),
            float(row.get("service_level_z") or 1.65), float(row.get("unit_cost") or 0))
            for row in csv.DictReader(handle)]

def load_sales(path: str | Path) -> list[dict]:
    rows = []
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            quantity = int(row["quantity"])
            if quantity < 0:
                raise ValueError("sales quantity cannot be negative")
            rows.append({"date": row["date"].strip(), "sku": row["sku"].strip(), "quantity": quantity})
    return rows

def write_report(results: list[InventoryResult], path: str | Path) -> None:
    columns = ["sku", "name", "current_stock", "average_daily_demand", "forecast_daily_demand",
        "lead_time_demand", "safety_stock", "reorder_point", "days_of_stock", "target_stock",
        "risk_status", "recommended_order_qty", "estimated_order_cost"]
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for result in results:
            row = {key: getattr(result, key) for key in columns}
            for key in ("average_daily_demand", "forecast_daily_demand", "lead_time_demand",
                        "safety_stock", "reorder_point", "estimated_order_cost"):
                row[key] = round(row[key], 2)
            if row["days_of_stock"] is not None:
                row["days_of_stock"] = round(row["days_of_stock"], 1)
            writer.writerow(row)
