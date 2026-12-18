class TestAssistantRag:
    def test_info_endpoint(self, client):
        r = client.get("/api/v1/assistant/info")
        assert r.status_code == 200
        body = r.json()
        assert body["rag"]["chunks"] > 10
        assert body["llm"]["model"]
        assert body["rates_stored"] >= 0
        assert body["finetune_dataset_path"]
        assert body["finetune_script"].endswith("finetune_assistant.py")

    def test_chat_open_question_always_gets_helpful_reply(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "o que é o currency tracker e para que serve?"})
        assert r.status_code == 200
        body = r.json()
        assert body["reply"]
        assert body["suggestions"]
        assert body["intent"] in ("fallback", "help")

    def test_chat_unknown_question_never_errors(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "xyz abc 123"})
        assert r.status_code == 200
        body = r.json()
        assert body["intent"] == "fallback"
        assert len(body["reply"]) > 10
        assert body["suggestions"]

    def test_chat_messages_are_persisted(self, client):
        before = client.get("/api/v1/assistant/info").json()["chat_messages"]
        client.post("/api/v1/assistant/chat", json={"message": "oi, tudo bem?"})
        after = client.get("/api/v1/assistant/info").json()["chat_messages"]
        assert after >= before + 2

    def test_chat_claim_is_answered_with_forecast_not_certainty(self, client):
        r = client.post("/api/v1/assistant/chat", json={
            "message": "meu amigo disse que o dólar vai disparar semana que vem, é verdade?"
        })
        assert r.status_code == 200
        body = r.json()
        assert body["intent"] == "claim"
        assert body["prediction"]
        low = body["reply"].lower()
        assert "certeza" in low or "garantir" in low
        assert not low.startswith("sim,")

    def test_chat_claim_without_currency_uses_usd(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "é verdade que vai subir?"})
        body = r.json()
        assert body["intent"] == "claim"
        assert body["reply"]

    def test_llm_grounded_guard(self):
        from backend.assistant.chat import _llm_reply_grounded

        ctx = "Cotação mais recente de BRL/USD: 5,7861."
        assert _llm_reply_grounded("A tendência projetada pelo modelo é de estabilidade.", "pergunta", ctx)
        assert _llm_reply_grounded("Hoje o USD está 5,7861.", "pergunta", ctx)
        assert not _llm_reply_grounded("O dólar bate 1,2165 semana que vem.", "pergunta", ctx)
        assert not _llm_reply_grounded("Sim, o dólar vai disparar semana que vem.", "pergunta", ctx)
        assert not _llm_reply_grounded(
            "A tendência projetada pelo modelo é de valorização, então o euro vai subir em 30 dias.",
            "pergunta", ctx,
        )
        assert not _llm_reply_grounded(
            "O euro está em alta, é melhor trazer para o Brasil.", "pergunta", ctx,
        )
        assert not _llm_reply_grounded(
            "O mercado está se movendo para o dólar, que está em queda.", "pergunta", ctx,
        )
        assert not _llm_reply_grounded("", "pergunta", ctx)

    def test_prediction_confidence_band_widens_with_level(self, client):
        r90 = client.get("/api/v1/predictions/BRL/USD", params={"horizon_days": 7, "confidence_level": 0.90})
        r99 = client.get("/api/v1/predictions/BRL/USD", params={"horizon_days": 7, "confidence_level": 0.99})
        assert r90.status_code == 200 and r99.status_code == 200
        w90 = r90.json()["predictions"][-1]["upper_bound"] - r90.json()["predictions"][-1]["lower_bound"]
        w99 = r99.json()["predictions"][-1]["upper_bound"] - r99.json()["predictions"][-1]["lower_bound"]
        assert w99 > w90
