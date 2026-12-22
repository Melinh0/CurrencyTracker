from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config.investments import compare, get_profile, list_profiles, simulate
from backend.storage.repository import RateRepository
from backend.api.dependencies import get_rate_repo
from backend.api.schemas import ExchangeRateLatest

router = APIRouter(prefix="/investments", tags=["Investments"])

async def _rate_row(repo: RateRepository, code: str):
    if code == "BRL":
        return None
    try:
        rates = await repo.get_latest_rates_all_pairs("BRL")
        return next(
            (r for r in rates if r.quote_currency_rel and r.quote_currency_rel.code == code),
            None,
        )
    except Exception:
        return None

async def _rate_to_brl(repo: RateRepository, code: str) -> Optional[float]:
    row = await _rate_row(repo, code)
    return float(row.rate) if row else None

@router.get("", summary="List currency investment profiles")
async def get_investment_currencies():
    return {"currencies": list_profiles()}

@router.get("/{currency}", summary="Passive income options for a currency")
async def get_investment_profile(
    currency: str,
    repo: RateRepository = Depends(get_rate_repo),
):
    profile = get_profile(currency)
    row = await _rate_row(repo, profile["currency"])
    result = dict(profile)
    result["rate_to_brl"] = float(row.rate) if row else None
    result["rate_timestamp"] = row.rate_timestamp if row else None
    return result

@router.get("/{currency}/compare", summary="Compare passive income instruments")
async def compare_instruments(
    currency: str,
    amount: float = Query(1000, gt=0),
    days: int = Query(30, ge=1, le=3650),
    repo: RateRepository = Depends(get_rate_repo),
):
    profile = get_profile(currency)
    rate = await _rate_to_brl(repo, profile["currency"])
    items = compare(profile, amount, days)
    for item in items:
        item["final_value_brl"] = item["final_value"] * rate if rate else None
        item["gain_brl"] = item["gain"] * rate if rate else None
    return {
        "currency": profile["currency"],
        "amount": amount,
        "days": days,
        "rate_to_brl": rate,
        "items": items,
    }

@router.get("/{currency}/simulate", summary="Simulate a passive income instrument")
async def simulate_investment(
    currency: str,
    instrument_id: str = Query(...),
    amount: float = Query(..., gt=0),
    days: int = Query(30, ge=1, le=3650),
    repo: RateRepository = Depends(get_rate_repo),
):
    profile = get_profile(currency)
    known_ids = [i["id"] for i in profile["instruments"]]
    if instrument_id not in known_ids:
        raise HTTPException(status_code=400, detail=f"Instrumento inválido para {profile['currency']}")

    result = simulate(profile, instrument_id, amount, days)

    rate = await _rate_to_brl(repo, profile["currency"])
    result["final_value_brl"] = result["final_value"] * rate if rate else None
    result["gain_brl"] = result["gain"] * rate if rate else None
    result["currency"] = profile["currency"]
    return result
