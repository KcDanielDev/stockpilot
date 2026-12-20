"""Demand forecasting and replenishment calculations."""
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from math import ceil, sqrt
from statistics import pstdev

from .models import InventoryResult, Product


def _daily_series(rows: Iterable[dict], sku: str) -> list[float]:
    totals: dict[date, int] = defaultdict(int)
    for row in rows:
        if row["sku"] == sku:
            totals[date.fromisoformat(row["date"])] += int(row["quantity"])
    if not totals:
        return []
    day, last = min(totals), max(totals)
    values = []
    while day <= last:
        values.append(float(totals.get(day, 0)))
        day += timedelta(days=1)
    return values

def weighted_moving_average(values: list[float], window: int = 7) -> float:
    """Forecast demand, weighting recent observations more heavily."""
    if window < 1:
        raise ValueError("window must be at least 1")
    recent = values[-window:]
    if not recent:
        return 0.0
    weights = range(1, len(recent) + 1)
    return sum(v * w for v, w in zip(recent, weights)) / sum(weights)

def analyze_product(product: Product, sales_rows: Iterable[dict], window: int = 7) -> InventoryResult:
    """Compute forecast, stock risk, and suggested order quantity for one product."""
    if product.current_stock < 0:
        raise ValueError(f"{product.sku}: current_stock cannot be negative")
    if product.lead_time_days < 1 or product.target_cover_days < 1:
        raise ValueError(f"{product.sku}: lead time and target cover must be positive")
    if product.service_level_z < 0 or product.unit_cost < 0:
        raise ValueError(f"{product.sku}: service level and unit cost cannot be negative")
    series = _daily_series(sales_rows, product.sku)
    average = sum(series) / len(series) if series else 0.0
    forecast = weighted_moving_average(series, window)
    variability = pstdev(series) if len(series) > 1 else 0.0
    lead_demand = forecast * product.lead_time_days
    safety = product.service_level_z * variability * sqrt(product.lead_time_days)
    reorder_point = lead_demand + safety
    days_left = product.current_stock / forecast if forecast else None
    target = ceil(forecast * (product.lead_time_days + product.target_cover_days) + safety)
    order_qty = max(0, target - product.current_stock)
    if product.current_stock <= reorder_point:
        status = "REORDER"
    elif product.current_stock < target:
        status = "WATCH"
    elif target > 0 and product.current_stock > target * 1.5:
        status = "OVERSTOCK"
    else:
        status = "HEALTHY"
    return InventoryResult(product.sku, product.name, product.current_stock, average, forecast,
        lead_demand, safety, reorder_point, days_left, target, status, order_qty,
        order_qty * product.unit_cost)

def analyze_inventory(products: Iterable[Product], sales_rows: Iterable[dict], window: int = 7) -> list[InventoryResult]:
    """Analyze products and reject duplicate SKUs."""
    product_list, sales = list(products), list(sales_rows)
    skus = [p.sku for p in product_list]
    if len(skus) != len(set(skus)):
        raise ValueError("products contains duplicate SKUs")
    return [analyze_product(p, sales, window) for p in product_list]
