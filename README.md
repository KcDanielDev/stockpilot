# StockPilot

Inventory intelligence for small businesses. StockPilot uses daily sales history and product settings to forecast demand, flag stock risks, and recommend replenishment quantities.

## Features

- SKU-level daily demand forecasts using a weighted moving average.
- Lead-time demand, safety stock, and reorder-point calculations.
- REORDER, WATCH, HEALTHY, and OVERSTOCK risk labels.
- Suggested order quantities and estimated order costs.
- CSV input and Excel-friendly CSV report output.
- Optional REST API with persistent SQLite product and sales records.
- Explainable, local-first calculations; no API key or external AI service.

## Quick start: command line

Python 3.10+ is required.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
stockpilot analyze --sales data/sample_sales.csv --products data/products.csv --output reports/inventory_report.csv
pytest
```

## REST API

Install the API extras and start the local server:

```bash
pip install -e ".[api,dev]"
stockpilot-api
```

Open the browser dashboard at http://127.0.0.1:8000/ and the interactive API documentation at http://127.0.0.1:8000/docs. The dashboard lets you add products, record sales, refresh forecasts, and review stock risk and suggested order quantities.

The API stores records in `stockpilot.db` in the current working directory by default. Set `STOCKPILOT_DB` to choose another database file.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/products` | Create a product |
| GET | `/products` | List products |
| DELETE | `/products/{sku}` | Delete a product and its sales |
| POST | `/sales` | Record a sale |
| GET | `/sales` | List sales; optional `?sku=SKU` filter |
| GET | `/inventory/analysis` | Run inventory analysis; optional `?window=7` |

Example product request:

```json
{
  "sku": "COF-001",
  "name": "Ground Coffee",
  "current_stock": 24,
  "lead_time_days": 5,
  "target_cover_days": 14,
  "service_level_z": 1.65,
  "unit_cost": 8.5
}
```

Example sale request:

```json
{
  "sku": "COF-001",
  "date": "2026-12-20",
  "quantity": 3
}
```

The API binds to localhost only and has no authentication. It is intended for local development; do not expose it directly to the public internet.

## Input schemas

For CLI imports, `products.csv` uses `sku,name,current_stock,lead_time_days,target_cover_days,service_level_z,unit_cost`.

`sales.csv` uses `date,sku,quantity` (date is YYYY-MM-DD; quantity is a non-negative integer). Duplicate SKU/date sales are aggregated; missing dates in the observed range count as zero sales.

## Forecasting method

The forecast is a weighted moving average over the most recent daily observations, with greater weight on recent days.

`safety stock = z × daily demand standard deviation × sqrt(lead time days)`

`reorder point = forecast daily demand × lead time + safety stock`

Suggested order quantity raises stock to forecast lead-time demand plus target cover and safety stock. This is decision support, not an automatic purchase order.

## Limitations

The baseline does not model holidays, promotions, price changes, stockouts, or complex seasonality. Sales can understate demand during stockouts. Review supplier lead times and assumptions; validate recommendations before buying.

## Development

```bash
pytest
ruff check .
```

## Roadmap

Dashboard, forecast backtesting, supplier and purchase-order tracking, stockout-aware demand estimation, authentication and multi-user access.

MIT licensed. See [LICENSE](LICENSE).
