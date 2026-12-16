from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
import structlog

from backend.api.dependencies import get_rate_repo
from backend.config.opportunities import SUPPORTED_CURRENCIES, assets_for
from backend.storage.repository import RateRepository

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])

logger = structlog.get_logger()

RISK_PENALTY = {"zero": 0.0, "baixo": 0.05}
CHEAP_BONUS_LIMIT = 100.0


def _observed_daily_return(history: List) -> Optional[float]:
    if len(history) < 10:
        return None
    first = float(history[0].price)
    last = float(history[-1].price)
    if first <= 0 or last <= 0:
        return None
    n = len(history) - 1
    observed = (last / first) ** (1.0 / n) - 1.0
    return max(min(observed, 0.02), -0.02)


async def _evaluate_asset(
    repo: RateRepository,
    asset: Dict[str, Any],
    amount: float,
    horizon_days: int,
) -> Dict[str, Any]:
    latest = await repo.get_latest_asset_quote(asset["id"])
    history = await repo.get_asset_quote_history(asset["id"], days=90, limit=1000)
    quotes_collected = len(history)

    unit_price = float(latest.price) if latest else asset.get("reference_price")
    source = latest.source if latest else ("referência" if asset.get("ticker") else "taxa de referência")

    yield_daily = (1.0 + asset["yield_pct"] / 100.0) ** (1.0 / 365.0) - 1.0
    observed = _observed_daily_return(history)
    expected_daily = yield_daily if observed is None else 0.5 * yield_daily + 0.5 * observed

    projected_value = amount * (1.0 + expected_daily) ** horizon_days
    projected_profit = projected_value - amount
    projected_pct = (projected_value / amount - 1.0) * 100.0 if amount else 0.0

    unit_cost = unit_price if unit_price else asset.get("minimum")
    score = projected_pct - RISK_PENALTY.get(asset["risk"], 0.05)
    if unit_cost is not None and unit_cost <= CHEAP_BONUS_LIMIT:
        score += 0.1

    return {
        "id": asset["id"],
        "name": asset["name"],
        "issuer": asset["issuer"],
        "kind": asset["kind"],
        "risk": asset["risk"],
        "liquidity": asset["liquidity"],
        "unit_note": asset["unit_note"],
        "currency": asset["currency"],
        "unit_price": round(unit_price, 4) if unit_price else None,
        "minimum": asset.get("minimum"),
        "yield_pct": asset["yield_pct"],
        "ticker": asset.get("ticker"),
        "source": source,
        "quotes_collected": quotes_collected,
        "uses_collected_data": observed is not None,
        "projected_value": round(projected_value, 2),
        "projected_profit": round(projected_profit, 2),
        "projected_pct": round(projected_pct, 4),
        "score": round(score, 4),
    }


@router.get("", summary="Low-risk cheap investment opportunities by currency")
async def list_opportunities(
    currency: str = Query(default="USD"),
    horizon_days: int = Query(default=30, ge=7, le=365),
    amount: float = Query(default=100.0, gt=0, le=1000000),
    repo: RateRepository = Depends(get_rate_repo),
):
    code = currency.upper()
    if code not in SUPPORTED_CURRENCIES:
        raise HTTPException(
            status_code=400,
            detail=f"Moeda sem catálogo: {code}. Disponíveis: {', '.join(SUPPORTED_CURRENCIES)}",
        )

    items = [
        await _evaluate_asset(repo, asset, amount, horizon_days)
        for asset in assets_for(code)
    ]
    items.sort(key=lambda i: i["score"], reverse=True)
    if items:
        items[0]["best"] = True

    return {
        "currency": code,
        "horizon_days": horizon_days,
        "amount": amount,
        "items": items,
        "best_id": items[0]["id"] if items else None,
        "disclaimer": "Projeção com juros de referência e dados coletados. Não é garantia de lucro.",
    }
