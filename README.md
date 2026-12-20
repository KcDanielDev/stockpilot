# StockPilot

Inventory intelligence for small businesses. StockPilot uses daily sales history and product settings to forecast demand, flag stock risks, and recommend replenishment quantities.

## Features
- SKU-level daily demand forecasts using a weighted moving average.
- Lead-time demand, safety stock, and reorder-point calculations.
- REORDER, WATCH, HEALTHY, and OVERSTOCK risk labels.
- Suggested order quantities and estimated order costs.
- CSV input and Excel-friendly CSV report output.
- Explainable, local-first calculations; no API key or external AI service.

## Quick start
Python 3.10+ is required.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
stockpilot analyze --sales data/sample_sales.csv --products data/products.csv --output reports/inventory_report.csv
pytest
```

## Input schemas
`products.csv`: `sku,name,current_stock,lead_time_days,target_cover_days,service_level_z,unit_cost`

`sales.csv`: `date,sku,quantity` (date is YYYY-MM-DD; quantity is a non-negative integer). Duplicate SKU/date sales are aggregated; missing dates in the observed range count as zero sales.

## Method
The forecast is a weighted moving average over the most recent daily observations, with greater weight on recent days. Safety stock is estimated as:

`z × daily demand standard deviation × sqrt(lead time days)`

Reorder point = forecast daily demand × lead time + safety stock.

Suggested order quantity raises stock to forecast lead-time demand plus target cover and safety stock. This is decision support, not an automatic purchase order.

## Limitations
The baseline does not model holidays, promotions, price changes, stockouts, or complex seasonality. Sales can understate demand during stockouts. Review supplier lead times and assumptions; validate recommendations before buying.

## Development
```bash
pytest
ruff check .
```

## Roadmap
API and dashboard, forecast backtesting, supplier and purchase-order tracking, stockout-aware demand estimation, and database persistence.

MIT licensed. See [LICENSE](LICENSE).
