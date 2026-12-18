import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Dict, List, Optional

import httpx
import structlog

from backend.storage.models import CrawlDocument
from backend.storage.repository import RateRepository

logger = structlog.get_logger()

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

KEYWORDS = (
    "invest", "treasury", "tesouro", "juros", "selic", "cdi", "etf", "bond",
    "yield", "renda fixa", "cambio", "câmbio", "dollar", "dólar", "euro",
    "inflation", "inflação", "fed", "banco central", "central bank",
    "money market", "bolsa", "b3", "ações", "rendimento",
)

SOURCES = [
    {
        "name": "google-news-br",
        "url": "https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419",
        "query": "tesouro selic OR renda fixa OR juros selic OR ETF monetário",
    },
    {
        "name": "google-news-mercados",
        "url": "https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419",
        "query": "dólar euro câmbio OR bolsa hoje OR treasury bonds",
    },
    {
        "name": "google-news-us",
        "url": "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en",
        "query": "treasury bonds yields OR money market fund OR fixed income ETF",
    },
]

def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'")
    return re.sub(r"\s+", " ", text).strip()

def matches_keywords(title: str, summary: str) -> bool:
    haystack = f"{title} {summary}".lower()
    return any(k in haystack for k in KEYWORDS)

def symbol_for(text: str) -> Optional[str]:
    text = text.lower()
    if any(k in text for k in ("dólar", "dolar", "dollar", "usd", "treasury", "t-bill", "fed ")):
        return "USD"
    if any(k in text for k in ("euro", "eur ", "bce", "ecb", "european central bank")):
        return "EUR"
    if any(k in text for k in ("iene", "jpy", "yen", "boj")):
        return "JPY"
    if any(k in text for k in ("libra", "gbp", "bank of england")):
        return "GBP"
    if any(k in text for k in ("real", "brl", "selic", "tesouro", "b3", "banco central do brasil")):
        return "BRL"
    return None

def parse_feed(xml_text: str, source_name: str) -> List[Dict]:
    items: List[Dict] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        if not title:
            continue
        summary = strip_html(item.findtext("description") or "")[:500]
        if not matches_keywords(title, summary):
            continue
        published = None
        pub_text = (item.findtext("pubDate") or "").strip()
        if pub_text:
            try:
                published = parsedate_to_datetime(pub_text).replace(tzinfo=None)
            except (TypeError, ValueError):
                published = None
        items.append({
            "source": source_name,
            "title": title[:300],
            "url": (item.findtext("link") or "").strip()[:500],
            "summary": summary,
            "published_at": published or datetime.utcnow(),
            "symbol": symbol_for(title + " " + summary),
        })
    return items

async def _fetch_feed(source: Dict, client: httpx.AsyncClient) -> List[Dict]:
    encoded = httpx.QueryParams({"q": source["query"]})["q"]
    url = source["url"].format(query=encoded)
    try:
        resp = await client.get(url)
    except Exception as e:
        logger.warning("feed indisponivel", source=source["name"], error=str(e))
        return []
    if resp.status_code != 200:
        logger.warning("feed com erro", source=source["name"], status=resp.status_code)
        return []
    return parse_feed(resp.text, source["name"])

async def crawl_investment_news(repo: RateRepository, limit_per_source: int = 8) -> int:
    saved = 0
    async with httpx.AsyncClient(timeout=25, follow_redirects=True, headers=_HEADERS) as client:
        for source in SOURCES:
            items = await _fetch_feed(source, client)
            known = {(d.title, d.source) for d in await repo.get_crawl_documents(hours=168, limit=300)}
            for item in items[:limit_per_source]:
                if (item["title"], item["source"]) in known:
                    continue
                document = CrawlDocument(
                    source=item["source"],
                    symbol=item["symbol"],
                    title=item["title"],
                    url=item["url"],
                    summary=item["summary"],
                    published_at=item["published_at"],
                    collected_at=datetime.utcnow(),
                )
                await repo.save_crawl_document(document)
                saved += 1
    if saved:
        logger.info("documentos de investimentos salvos", count=saved)
    return saved
