import asyncio
import time
from typing import Any, Callable, Coroutine, Dict, Optional

import structlog

from backend.api.routes.predictions import _statistical_forecast
from backend.assistant.knowledge_graph import get_knowledge_graph
from backend.config.investments import get_profile
from backend.config.settings import get_settings

logger = structlog.get_logger()

DEFAULT_TTL_SECONDS = 300

class ContextCache:

    def __init__(self, ttl_seconds: int = DEFAULT_TTL_SECONDS):
        self.ttl = ttl_seconds
        self._store: Dict[str, Any] = {}
        self._expires: Dict[str, float] = {}
        self._lock = asyncio.Lock()

    async def get_or_build(self, key: str, builder: Callable[..., Coroutine[Any, Any, Any]], *args, **kwargs) -> Any:
        async with self._lock:
            now = time.monotonic()
            expires = self._expires.get(key, 0)
            if key in self._store and now < expires:
                return self._store[key]
            try:
                value = await builder(*args, **kwargs)
            except Exception as e:
                logger.warning("cag: falha ao construir contexto", key=key, error=str(e))
                return self._store.get(key)
            self._store[key] = value
            self._expires[key] = now + self.ttl
            return value

    def invalidate(self, prefix: Optional[str] = None):
        if prefix is None:
            self._store.clear()
            self._expires.clear()
            return
        for key in [k for k in self._store if k.startswith(prefix)]:
            self._store.pop(key, None)
            self._expires.pop(key, None)

_cache: Optional[ContextCache] = None

def get_context_cache() -> ContextCache:
    global _cache
    if _cache is None:
        _cache = ContextCache()
    return _cache

async def market_snapshot(repo, base: str = "BRL") -> str:
    lines = []
    for quote in ("USD", "EUR", "GBP", "JPY"):
        try:
            rate = await repo.get_latest_rate(base, quote)
            if rate:
                lines.append(
                    f"{base}/{quote} agora: {_fmt(rate.rate, 4)} "
                    f"em {rate.rate_timestamp.strftime('%d/%m %H:%M')}"
                )
        except Exception:
            continue
    return "\n".join(lines)

async def forecast_snapshot(repo, base: str, quote: str) -> str:
    parts = []
    for horizon in (7, 30):
        try:
            forecast = await _statistical_forecast(repo, base, quote, horizon, "auto", 0.95)
            last = forecast["predictions"][-1]
            first = forecast["predictions"][0]
            pct = (last["predicted_rate"] / first["predicted_rate"] - 1) * 100
            parts.append(
                f"Projeção {base}/{quote} em {horizon} dias: {_fmt(last['predicted_rate'], 4)} "
                f"({pct:+.2f}%), faixa 95% {_fmt(last['lower_bound'], 4)} a {_fmt(last['upper_bound'], 4)}"
            )
        except Exception:
            continue
    return "\n".join(parts)

async def opportunities_snapshot(repo, currency: str) -> str:
    from backend.api.routes.opportunities import _evaluate_asset
    from backend.config.opportunities import assets_for

    items = [await _evaluate_asset(repo, a, 100.0, 90) for a in assets_for(currency)]
    items.sort(key=lambda i: i["score"], reverse=True)
    lines = []
    for i, item in enumerate(items[:3], start=1):
        lines.append(
            f"{i}. {item['name']}: {item['yield_pct']}% ao ano, risco {item['risk']}, "
            f"preço {_fmt(item['unit_price'], 2) if item['unit_price'] else item['unit_note']}, "
            f"90 dias projetam {item['projected_pct']:+.2f}%"
        )
    return "\n".join(lines)

async def fixed_income_snapshot(currency: str) -> str:
    profile = get_profile(currency)
    lines = [f"Renda fixa em {currency} ({profile['risk_free_rate_name']} ~{profile['risk_free_reference_pct']}% ao ano):"]
    for instrument in profile["instruments"][:4]:
        lines.append(
            f"- {instrument['name']}: {instrument['reference_yield_pct']}% ao ano, "
            f"risco {instrument['risk']}, mínimo {instrument['minimum']}"
        )
    return "\n".join(lines)

async def news_snapshot(repo, symbol: Optional[str] = None) -> str:
    documents = await repo.get_crawl_documents(symbol=symbol, hours=72, limit=4)
    if not documents:
        return "Sem notícias coletadas recentemente."
    lines = []
    for d in documents:
        lines.append(f"- {d.title} (fonte: {d.source}, símbolo: {d.symbol or 'geral'})")
    return "Notícias coletadas:\n" + "\n".join(lines)

async def knowledge_snapshot(question: str) -> str:
    graph = get_knowledge_graph()
    facts = graph.facts_for_query(question, limit=8)
    return "\n".join(facts)

def _fmt(value, decimals: int = 4) -> str:
    try:
        s = f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return str(value)
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

async def build_chat_context(repo, question: str, currency: Optional[str] = None) -> str:
    settings = get_settings()
    base = settings.base_currency.upper()
    cache = get_context_cache()
    code = (currency or "USD").upper()

    market = await cache.get_or_build(f"market-{base}", market_snapshot, repo, base)
    knowledge = await cache.get_or_build(f"kag-{question[:60]}", knowledge_snapshot, question)
    opportunities = await cache.get_or_build(f"opp-{code}", opportunities_snapshot, repo, code)
    fixed = await cache.get_or_build(f"fi-{code}", fixed_income_snapshot, code)
    forecast = await cache.get_or_build(f"fc-{base}-{code}", forecast_snapshot, repo, base, code)
    news = await cache.get_or_build(f"news-{code}", news_snapshot, repo, code if code != "BRL" else None)

    parts = [p for p in (market, forecast, opportunities, fixed, knowledge, news) if p]
    return "\n\n".join(parts)
