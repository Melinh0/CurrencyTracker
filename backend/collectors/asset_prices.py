from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

import httpx
import structlog

from backend.config.opportunities import ASSETS
from backend.storage.models import AssetQuote
from backend.storage.repository import RateRepository

logger = structlog.get_logger()

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}


async def fetch_yahoo_price(client: httpx.AsyncClient, symbol: str) -> Optional[Tuple[float, datetime]]:
    resp = await client.get(
        YAHOO_CHART_URL.format(symbol=symbol),
        params={"range": "5d", "interval": "1d"},
    )
    if resp.status_code != 200:
        logger.warning("yahoo respondeu erro", symbol=symbol, status=resp.status_code)
        return None
    data = resp.json().get("chart", {}).get("result") or []
    if not data:
        return None
    meta = data[0].get("meta", {})
    price = meta.get("regularMarketPrice")
    if price is None:
        closes = ((data[0].get("indicators", {}).get("quote") or [{}])[0].get("close") or [])
        closes = [c for c in closes if c is not None]
        price = closes[-1] if closes else None
    if price is None:
        return None
    ts_epoch = meta.get("regularMarketTime")
    ts = datetime.utcfromtimestamp(ts_epoch) if ts_epoch else datetime.utcnow()
    return float(price), ts


async def fetch_prices(symbols: List[str]) -> Dict[str, Tuple[float, datetime]]:
    out: Dict[str, Tuple[float, datetime]] = {}
    async with httpx.AsyncClient(timeout=25, follow_redirects=True, headers=_HEADERS) as client:
        for symbol in symbols:
            try:
                result = await fetch_yahoo_price(client, symbol)
            except Exception as e:
                logger.warning("falha ao buscar ativo", symbol=symbol, error=str(e))
                continue
            if result:
                out[symbol.upper()] = result
    return out


async def collect_asset_quotes(repo: RateRepository) -> int:
    tickers = [a["ticker"] for a in ASSETS if a.get("ticker")]
    if not tickers:
        return 0
    try:
        prices = await fetch_prices(tickers)
    except Exception as e:
        logger.warning("coleta de ativos falhou", error=str(e))
        return 0

    saved = 0
    now = datetime.utcnow()
    for asset in ASSETS:
        ticker = asset.get("ticker")
        if not ticker or ticker.upper() not in prices:
            continue
        price, ts = prices[ticker.upper()]
        latest = await repo.get_latest_asset_quote(asset["id"])
        if latest and abs(float(latest.price) - price) < 1e-9 and (now - latest.price_timestamp).total_seconds() < 3600:
            continue
        quote = AssetQuote(
            asset_id=asset["id"],
            currency=asset["currency"],
            price=Decimal(str(round(price, 6))),
            source="yahoo",
            price_timestamp=ts,
            collected_at=now,
        )
        await repo.save_asset_quote(quote)
        saved += 1
    if saved:
        logger.info("cotacoes de ativos salvas", count=saved)
    return saved
