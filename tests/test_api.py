from fastapi.testclient import TestClient

from stockpilot.api import app


def test_product_sales_and_analysis_flow(tmp_path, monkeypatch):
    from stockpilot import api

    monkeypatch.setattr(api, "DATABASE_PATH", tmp_path / "test-stockpilot.db")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        product = {
            "sku": "SKU-1",
            "name": "Coffee",
            "current_stock": 8,
            "lead_time_days": 3,
            "target_cover_days": 7,
            "unit_cost": 2.5,
        }
        response = client.post("/products", json=product)
        assert response.status_code == 201
        assert client.post("/products", json=product).status_code == 409

        sale = {"sku": "SKU-1", "date": "2026-12-01", "quantity": 4}
        assert client.post("/sales", json=sale).status_code == 201
        assert client.post("/sales", json={**sale, "date": "not-a-date"}).status_code == 422

        analysis = client.get("/inventory/analysis").json()
        assert len(analysis) == 1
        assert analysis[0]["sku"] == "SKU-1"
        assert analysis[0]["forecast_daily_demand"] == 4

        assert client.delete("/products/SKU-1").status_code == 200
        assert client.get("/products").json() == []
