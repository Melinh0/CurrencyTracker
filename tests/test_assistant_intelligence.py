import asyncio

from backend.assistant.context_cache import ContextCache
from backend.assistant.knowledge_graph import get_knowledge_graph
from backend.assistant.planner import build_investment_plan
from backend.crawlers.news import parse_feed, symbol_for

class TestKnowledgeGraph:
    def test_graph_has_currencies_and_instruments(self):
        graph = get_knowledge_graph()
        assert "currency-BRL" in graph.nodes
        assert "currency-EUR" in graph.nodes
        offers = [e["dst"] for e in graph.edges if e["src"] == "currency-USD" and e["rel"] == "oferece"]
        assert any("asset-sgov" in o for o in offers)

    def test_facts_for_currency_mentions_instruments(self):
        graph = get_knowledge_graph()
        facts = graph.facts_for_currency("BRL")
        text = " | ".join(facts)
        assert "Tesouro Selic" in text or "CDB" in text

    def test_query_returns_related_facts(self):
        graph = get_knowledge_graph()
        facts = graph.facts_for_query("onde aplicar euro com pouco risco")
        assert facts
        assert any("XEON" in f or "euro" in f.lower() for f in facts)

    def test_instruments_for_currency(self):
        graph = get_knowledge_graph()
        names = graph.instruments_for_currency("USD")
        assert any("SGOV" in n for n in names)

class TestContextCache:
    def test_caches_builder_result(self):
        calls = []

        async def builder(x):
            calls.append(x)
            return x * 2

        async def run():
            cache = ContextCache(ttl_seconds=60)
            first = await cache.get_or_build("k", builder, 21)
            second = await cache.get_or_build("k", builder, 21)
            return first, second

        first, second = asyncio.run(run())
        assert first == 42 and second == 42
        assert len(calls) == 1

    def test_invalidate_prefix(self):
        async def builder():
            return "v"

        async def run():
            cache = ContextCache(ttl_seconds=60)
            await cache.get_or_build("a-1", builder)
            await cache.get_or_build("b-1", builder)
            cache.invalidate("a-")
            return "a-1" in cache._store, "b-1" in cache._store

        gone, kept = asyncio.run(run())
        assert gone is False and kept is True

class TestPlanner:
    def test_brl_plan_with_small_amount(self, client):
        repo = asyncio.run(__import__("backend.api.dependencies", fromlist=["get_rate_repo"]).get_rate_repo())
        plan = asyncio.run(build_investment_plan(repo, "BRL", 50, 90))
        assert plan.currency == "BRL"
        assert plan.steps
        assert plan.ranked_options
        assert plan.projection["projected_value"] > 50
        assert plan.projection["best_id"] in {"tesouro-selic", "cdb-cdi", "lci-lca"}

    def test_usd_tiny_amount_mentions_saving_step(self, client):
        repo = asyncio.run(__import__("backend.api.dependencies", fromlist=["get_rate_repo"]).get_rate_repo())
        plan = asyncio.run(build_investment_plan(repo, "USD", 1, 30))
        text = " ".join(plan.steps).lower()
        assert plan.currency == "USD"
        assert plan.ranked_options
        assert any(k in text for k in ("rendendo", "fração", "aplique", "longe do mínimo"))
        assert "3650" not in text

    def test_plan_is_deterministic_in_ranking(self, client):
        repo = asyncio.run(__import__("backend.api.dependencies", fromlist=["get_rate_repo"]).get_rate_repo())
        first = asyncio.run(build_investment_plan(repo, "BRL", 50, 90))
        second = asyncio.run(build_investment_plan(repo, "BRL", 50, 90))
        assert first.projection["best_id"] == second.projection["best_id"]

class TestNewsParser:
    FEED = """
    <rss version="2.0"><channel>
      <item>
        <title>Juros do Tesouro Selic sobem e renda fixa atrai investidores</title>
        <link>https://exemplo.com/1</link>
        <pubDate>Thu, 17 Dec 2026 10:00:00 GMT</pubDate>
        <description>&lt;p&gt;CDI em alta e tesouro direto.&lt;/p&gt;</description>
      </item>
      <item>
        <title>Receita de bolo de chocolate faz sucesso</title>
        <link>https://exemplo.com/2</link>
        <description>Culinária caseira.</description>
      </item>
      <item>
        <title>Dollar strengthens as Fed hints at slower cuts</title>
        <link>https://exemplo.com/3</link>
        <description>Treasury yields rise.</description>
      </item>
    </channel></rss>
    """

    def test_parse_feed_filters_and_maps_symbols(self):
        items = parse_feed(self.FEED, "teste")
        titles = [i["title"] for i in items]
        assert len(items) == 2
        assert items[0]["symbol"] == "BRL"
        assert any("Dollar" in t for t in titles)
        assert items[0]["summary"].startswith("CDI")

    def test_symbol_for_mapping(self):
        assert symbol_for("Dólar sobe contra o euro") == "USD"
        assert symbol_for("Selic e Tesouro direto") == "BRL"
        assert symbol_for("Receita de bolo") is None

class TestChatPlanIntent:
    def test_plan_with_one_euro(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "quero um plano de investimento com 1 euro"})
        body = r.json()
        assert body["intent"] == "plan"
        assert body["plan"]["currency"] == "EUR"
        assert body["plan"]["amount"] == 1
        assert "Projeção" in body["reply"] or "projeção" in body["reply"]

    def test_plan_with_reais_uses_brl(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "monte um plano com 50 reais para 90 dias"})
        body = r.json()
        assert body["intent"] == "plan"
        assert body["plan"]["currency"] == "BRL"
        assert body["plan"]["horizon_days"] == 90

    def test_plan_without_amount_asks(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "quero montar um plano de investimentos"})
        body = r.json()
        assert body["intent"] == "plan"
        assert "Quanto" in body["reply"]

    def test_news_intent_reply(self, client):
        r = client.post("/api/v1/assistant/chat", json={"message": "tem alguma notícia sobre investimentos hoje?"})
        body = r.json()
        assert body["intent"] == "news"
        assert body["reply"]
