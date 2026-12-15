class TestHealthAndRates:
    def test_health(self, client):
        r = client.get("/api/v1/health/")
        assert r.status_code == 200
        assert r.json()["status"] in ("healthy", "degraded")

    def test_latest_rates(self, client):
        r = client.get("/api/v1/rates/BRL/latest")
        assert r.status_code == 200
        data = r.json()
        quotes = {item["quote"] for item in data}
        assert {"USD", "EUR"} <= quotes
        assert all(item["rate"] > 0 for item in data)

    def test_prediction_endpoint(self, client):
        r = client.get("/api/v1/predictions/BRL/USD", params={"horizon_days": 7})
        assert r.status_code == 200
        body = r.json()
        assert body["base"] == "BRL" and body["quote"] == "USD"
        assert len(body["predictions"]) == 7
        for p in body["predictions"]:
            assert p["lower_bound"] <= p["predicted_rate"] <= p["upper_bound"]

    def test_prediction_follows_recent_series(self, client):
        rates = client.get("/api/v1/rates/BRL/latest").json()
        usd = next(r for r in rates if r["quote"] == "USD")
        body = client.get("/api/v1/predictions/BRL/USD", params={"horizon_days": 14}).json()
        first = body["predictions"][0]["predicted_rate"]
        assert abs(first / usd["rate"] - 1) < 0.03
        widths = [p["upper_bound"] - p["lower_bound"] for p in body["predictions"]]
        assert widths[-1] > widths[0]


class TestSimulate:
    def test_simulate_base_amount(self, client):
        r = client.post("/api/v1/assistant/simulate", json={
            "base_currency": "BRL", "quote_currency": "USD",
            "amount": 1000, "horizon_days": 7,
        })
        assert r.status_code == 200
        sim = r.json()
        assert sim["base"] == "BRL" and sim["quote"] == "USD"
        assert sim["invested_base"] == 1000
        assert sim["units"] > 0
        assert len(sim["predictions"]) == 7
        assert sim["final"]["verdict"] in ("valoriza", "desvaloriza", "estavel")
        f = sim["final"]
        assert f["future_value_lower"] <= f["future_value"] <= f["future_value_upper"]
        expected_pnl = f["future_value"] - 1000
        assert abs(f["pnl"] - expected_pnl) < 0.01

    def test_simulate_amount_in_quote(self, client):
        r = client.post("/api/v1/assistant/simulate", json={
            "base_currency": "BRL", "quote_currency": "EUR",
            "amount": 200, "amount_in_quote": True, "horizon_days": 30,
        })
        assert r.status_code == 200
        sim = r.json()
        assert sim["units"] == 200
        assert sim["invested_base"] > 0
        assert len(sim["predictions"]) == 30

    def test_simulate_unknown_pair_404(self, client):
        r = client.post("/api/v1/assistant/simulate", json={
            "base_currency": "BRL", "quote_currency": "XXX", "amount": 100, "horizon_days": 7,
        })
        assert r.status_code == 404

    def test_simulate_invalid_amount(self, client):
        r = client.post("/api/v1/assistant/simulate", json={
            "base_currency": "BRL", "quote_currency": "USD", "amount": -5, "horizon_days": 7,
        })
        assert r.status_code == 422

    def test_simulate_horizon_clamped_by_schema(self, client):
        r = client.post("/api/v1/assistant/simulate", json={
            "base_currency": "BRL", "quote_currency": "USD", "amount": 100, "horizon_days": 500,
        })
        assert r.status_code == 422


class TestChat:
    def test_chat_simulate(self, client):
        r = client.post("/api/v1/assistant/chat", json={
            "message": "Comprei R$ 1.000 em dólar. Vai valorizar em 7 dias?"
        })
        assert r.status_code == 200
        body = r.json()
        assert body["intent"] == "simulate"
        assert body["simulation"] is not None
        assert body["simulation"]["quote"] == "USD"
        assert body["simulation"]["horizon_days"] == 7
        assert body["context"]["quote"] == "USD"
        assert body["horizon_options"]
        assert body["suggestions"]
        assert "valoriza" in body["reply"].lower() or "desvaloriza" in body["reply"].lower() or "estável" in body["reply"].lower()

    def test_chat_change_horizon_via_context(self, client):
        r1 = client.post("/api/v1/assistant/chat", json={
            "message": "Simule R$ 500 em euro para 7 dias"
        })
        ctx = r1.json()["context"]
        r2 = client.post("/api/v1/assistant/chat", json={"message": "e em 30 dias?", "context": ctx})
        body = r2.json()
        assert body["simulation"]["horizon_days"] == 30
        assert body["simulation"]["quote"] == "EUR"
        assert body["simulation"]["amount"] == 500

    def test_chat_predict(self, client):
        r = client.post("/api/v1/assistant/chat", json={
            "message": "Qual a previsão do euro para 14 dias?"
        })
        body = r.json()
        assert body["intent"] == "predict"
        assert body["prediction"]["quote"] == "EUR"
        assert len(body["prediction"]["predictions"]) == 14

    def test_chat_greeting_and_help_and_fallback(self, client):
        assert client.post("/api/v1/assistant/chat", json={"message": "oi"}).json()["intent"] == "greeting"
        assert client.post("/api/v1/assistant/chat", json={"message": "ajuda"}).json()["intent"] == "help"
        assert client.post("/api/v1/assistant/chat", json={"message": "xyz abc"}).json()["intent"] == "fallback"

    def test_chat_simulate_missing_amount(self, client):
        body = client.post("/api/v1/assistant/chat", json={"message": "quero simular em dólar"}).json()
        assert body["intent"] == "simulate"
        assert body["simulation"] is None
        assert "valor" in body["reply"].lower()

    def test_chat_amount_in_quote(self, client):
        body = client.post("/api/v1/assistant/chat", json={
            "message": "Simule 300 dólares em 60 dias"
        }).json()
        sim = body["simulation"]
        assert sim["amount_in_quote"] is True
        assert sim["amount"] == 300
        assert sim["units"] == 300
