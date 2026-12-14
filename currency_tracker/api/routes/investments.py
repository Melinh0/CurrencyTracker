from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query

from currency_tracker.config.investments import get_profile, list_profiles, simulate
from currency_tracker.storage.repository import RateRepository
from currency_tracker.api.dependencies import get_rate_repo
from currency_tracker.api.schemas import ExchangeRateLatest

router = APIRouter(prefix="/investments", tags=["Investments"])


@router.get("", summary="List currency investment profiles")
async def get_investment_currencies():
    return {"currencies": list_profiles()}


@router.get("/{currency}", summary="Passive income options for a currency")
async def get_investment_profile(
    currency: str,
    repo: RateRepository = Depends(get_rate_repo),
):
    profile = get_profile(currency)

    rate_row = None
    if profile["currency"] != "BRL":
        try:
            rates = await repo.get_latest_rates_all_pairs("BRL")
            for r in rates:
                if r.quote_currency_rel and r.quote_currency_rel.code == profile["currency"]:
                    rate_row = r
                    break
        except Exception:
            rate_row = None

    result = dict(profile)
    result["rate_to_brl"] = float(rate_row.rate) if rate_row else None
    result["rate_timestamp"] = rate_row.rate_timestamp if rate_row else None
    return result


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

    brl_final = None
    brl_gain = None
    if profile["currency"] != "BRL":
        try:
            rates = await repo.get_latest_rates_all_pairs("BRL")
            row = next(
                (r for r in rates if r.quote_currency_rel and r.quote_currency_rel.code == profile["currency"]),
                None,
            )
            if row:
                brl_final = result["final_value"] * float(row.rate)
                brl_gain = result["gain"] * float(row.rate)
        except Exception:
            brl_final = None
            brl_gain = None

    result["final_value_brl"] = brl_final
    result["gain_brl"] = brl_gain
    result["currency"] = profile["currency"]
    return result