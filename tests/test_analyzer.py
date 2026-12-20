from stockpilot.analyzer import analyze_inventory, analyze_product, weighted_moving_average
from stockpilot.models import Product


def test_weighted_moving_average_weights_recent_values_more():
    assert weighted_moving_average([1, 3], 2) == 7 / 3

def test_empty_sales_returns_zero_forecast():
    result = analyze_product(Product("A1", "Item", 10, 3, 7), [])
    assert result.forecast_daily_demand == 0
    assert result.recommended_order_qty == 0
    assert result.days_of_stock is None

def test_low_stock_is_flagged_for_reorder():
    p = Product("A1", "Item", 2, 3, 7, 1.65, 5)
    sales = [{"date": f"2026-01-0{i}", "sku": "A1", "quantity": 4} for i in range(1, 8)]
    result = analyze_product(p, sales)
    assert result.risk_status == "REORDER"
    assert result.recommended_order_qty > 0

def test_duplicate_skus_are_rejected():
    p = Product("A1", "Item", 2, 3, 7)
    try:
        analyze_inventory([p, p], [])
    except ValueError as error:
        assert "duplicate SKUs" in str(error)
    else:
        raise AssertionError("Expected duplicate SKU validation")

def test_sales_on_same_day_are_aggregated():
    p = Product("A1", "Item", 100, 2, 5)
    sales = [{"date": "2026-01-01", "sku": "A1", "quantity": 2},
             {"date": "2026-01-01", "sku": "A1", "quantity": 3},
             {"date": "2026-01-02", "sku": "A1", "quantity": 5}]
    assert analyze_product(p, sales).average_daily_demand == 5

def test_overstock_is_flagged():
    p = Product("A1", "Item", 1000, 2, 5)
    sales = [{"date": f"2026-01-0{i}", "sku": "A1", "quantity": 2} for i in range(1, 8)]
    assert analyze_product(p, sales).risk_status == "OVERSTOCK"
