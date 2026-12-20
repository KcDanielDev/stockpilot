"""Domain models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    current_stock: int
    lead_time_days: int
    target_cover_days: int
    service_level_z: float = 1.65
    unit_cost: float = 0.0

@dataclass(frozen=True)
class InventoryResult:
    sku: str
    name: str
    current_stock: int
    average_daily_demand: float
    forecast_daily_demand: float
    lead_time_demand: float
    safety_stock: float
    reorder_point: float
    days_of_stock: float | None
    target_stock: int
    risk_status: str
    recommended_order_qty: int
    estimated_order_cost: float
