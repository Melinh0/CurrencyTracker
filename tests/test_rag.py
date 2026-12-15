import pytest

from backend.assistant.rag import get_rag, RAGIndex, _normalize, _tokenize


class TestRAGIndex:
    def test_index_builds_with_chunks(self):
        rag = get_rag()
        stats = rag.stats()
        assert stats["chunks"] > 10
        assert stats["documents"] >= 10
        assert stats["backend"] in ("tfidf", "token-overlap")

    def test_retrieve_relevant_chunk_for_forecast_question(self):
        rag = get_rag()
        hits = rag.retrieve("como funciona a previsão do dólar para os próximos dias?", k=3)
        assert hits
        assert all(h["score"] > 0 for h in hits)
        titles = " ".join(h["title"].lower() for h in hits)
        texts = " ".join(h["text"].lower() for h in hits)
        assert "previs" in titles or "previs" in texts

    def test_retrieve_relevant_chunk_for_revolut_investments(self):
        rag = get_rag()
        hits = rag.retrieve("posso receber renda passiva com euro na revolut?", k=3)
        assert hits
        blob = " ".join(h["text"].lower() for h in hits)
        assert "revolut" in blob

    def test_context_for_returns_formatted_text(self):
        rag = get_rag()
        ctx = rag.context_for("como crio um alerta de cotação?")
        assert "Base de conhecimento" in ctx

    def test_retrieve_empty_query(self):
        rag = get_rag()
        assert rag.retrieve("") == []

    def test_normalize_strips_accents(self):
        assert _normalize("Previsão do Dólar") == "previsao do dolar"
        assert _tokenize("R$ 1.000,50 em euro") == ["r", "1", "000", "50", "em", "euro"]

    def test_fallback_token_overlap_backend(self):
        rag = RAGIndex()
        rag._vectorizer = None
        rag._matrix = None
        rag._backend = "token-overlap"
        hits = rag.retrieve("renda passiva em euro revolut", k=6, min_score=0.05)
        assert hits
        assert all(h["score"] > 0 for h in hits)
        blob = " ".join(h["text"].lower() for h in hits)
        assert "revolut" in blob or "renda passiva" in blob
