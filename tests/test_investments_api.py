class TestInvestmentProfiles:
    def test_list_currencies(self, client):
        r = client.get("/api/v1/investments")
        assert r.status_code == 200
        currencies = {c["currency"] for c in r.json()["currencies"]}
        assert {"BRL", "USD", "EUR", "GBP", "JPY", "CHF", "AUD", "CAD"} <= currencies

    def test_profile_has_complete_instruments(self, client):
        r = client.get("/api/v1/investments/EUR")
        assert r.status_code == 200
        profile = r.json()
        assert profile["currency"] == "EUR"
        assert len(profile["instruments"]) >= 5
        for item in profile["instruments"]:
            assert item["risk"] in ("zero", "baixo", "moderado")
            assert item["kind"]
            assert item["where"]
            assert item["notes"]
            assert item["reference_yield_pct"] > 0
            assert item["minimum"]

    def test_unknown_currency_falls_back_to_brl(self, client):
        r = client.get("/api/v1/investments/XYZ")
        assert r.status_code == 200
        assert r.json()["currency"] == "BRL"

    def test_rate_to_brl_present(self, client):
        r = client.get("/api/v1/investments/USD")
        assert r.status_code == 200
        assert r.json()["rate_to_brl"] and r.json()["rate_to_brl"] > 0


class TestSimulateInvestment:
    def test_simulate_known_instrument(self, client):
        r = client.get(
            "/api/v1/investments/BRL/simulate",
            params={"instrument_id": "tesouro-selic", "amount": 10000, "days": 365},
        )
        assert r.status_code == 200
        sim = r.json()
        assert sim["currency"] == "BRL"
        assert sim["final_value"] > 10000
        assert sim["gain"] == sim["final_value"] - 10000
        assert 10.65 < sim["effective_pct"] < 11.3

    def test_simulate_invalid_instrument(self, client):
        r = client.get(
            "/api/v1/investments/BRL/simulate",
            params={"instrument_id": "nao-existe", "amount": 100, "days": 30},
        )
        assert r.status_code == 400


class TestCompareInvestment:
    def test_compare_returns_all_instruments_sorted(self, client):
        profile = client.get("/api/v1/investments/EUR").json()
        r = client.get(
            "/api/v1/investments/EUR/compare",
            params={"amount": 5000, "days": 90},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["currency"] == "EUR"
        assert body["amount"] == 5000
        assert body["days"] == 90
        assert len(body["items"]) == len(profile["instruments"])
        gains = [item["final_value"] for item in body["items"]]
        assert gains == sorted(gains, reverse=True)
        for item in body["items"]:
            assert item["final_value"] > 5000
            assert item["risk"] in ("zero", "baixo", "moderado")
            assert item["kind"]
            assert item["final_value_brl"] is None or item["final_value_brl"] > 0

    def test_compare_zero_risk_never_loses(self, client):
        body = client.get(
            "/api/v1/investments/BRL/compare",
            params={"amount": 1000, "days": 30},
        ).json()
        for item in body["items"]:
            assert item["gain"] >= 0

    def test_compare_invalid_amount(self, client):
        r = client.get(
            "/api/v1/investments/USD/compare",
            params={"amount": 0, "days": 30},
        )
        assert r.status_code == 422
