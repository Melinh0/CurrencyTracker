import asyncio
from datetime import datetime, timedelta
from decimal import Decimal


class TestOpportunities:
    def test_usd_list_has_best_and_projection(self, client):
        r = client.get("/api/v1/opportunities", params={"currency": "USD", "horizon_days": 30, "amount": 100})
        assert r.status_code == 200
        body = r.json()
        assert body["currency"] == "USD"
        assert len(body["items"]) >= 3
        best = [i for i in body["items"] if i.get("best")]
        assert len(best) == 1
        assert body["best_id"] == body["items"][0]["id"]
        assert best[0]["projected_value"] > 100
        assert round(best[0]["projected_value"] - 100, 2) == best[0]["projected_profit"]
        assert "garantia" in body["disclaimer"].lower()

    def test_brl_works_without_collected_quotes(self, client):
        r = client.get("/api/v1/opportunities", params={"currency": "BRL", "horizon_days": 90, "amount": 1000})
        assert r.status_code == 200
        body = r.json()
        names = {i["id"] for i in body["items"]}
        assert {"tesouro-selic", "cdb-cdi"} <= names
        for item in body["items"]:
            assert item["quotes_collected"] == 0
            assert item["projected_value"] > 1000
            assert item["minimum"] is not None

    def test_unknown_currency_returns_400(self, client):
        r = client.get("/api/v1/opportunities", params={"currency": "XXX"})
        assert r.status_code == 400

    def test_collected_quotes_feed_price_and_projection(self, client):
        from backend.api.dependencies import get_rate_repo
        from backend.storage.models import AssetQuote

        repo = asyncio.run(get_rate_repo())
        now = datetime.utcnow()
        for i in range(12):
            quote = AssetQuote(
                asset_id="sgov",
                currency="USD",
                price=Decimal(str(100.0 + i * 0.05)),
                source="stooq",
                price_timestamp=now - timedelta(minutes=15 * (12 - i)),
                collected_at=now,
            )
            asyncio.run(repo.save_asset_quote(quote))

        r = client.get("/api/v1/opportunities", params={"currency": "USD", "horizon_days": 30, "amount": 100})
        assert r.status_code == 200
        item = next(i for i in r.json()["items"] if i["id"] == "sgov")
        assert item["quotes_collected"] >= 12
        assert item["unit_price"] == 100.55
        assert item["uses_collected_data"] is True
        assert item["source"] == "stooq"

    def test_horizon_increases_projected_value(self, client):
        r30 = client.get("/api/v1/opportunities", params={"currency": "USD", "horizon_days": 30, "amount": 100})
        r180 = client.get("/api/v1/opportunities", params={"currency": "USD", "horizon_days": 180, "amount": 100})
        assert r30.status_code == 200 and r180.status_code == 200
        v30 = r30.json()["items"][0]["projected_value"]
        v180 = r180.json()["items"][0]["projected_value"]
        assert v180 > v30
