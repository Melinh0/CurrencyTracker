from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List

from backend.api.routes.predictions import _statistical_forecast
from backend.config.opportunities import assets_for
from backend.assistant.context_cache import (
    fixed_income_snapshot,
    opportunities_snapshot,
)
from backend.storage.repository import RateRepository

@dataclass
class InvestmentPlan:
    currency: str
    amount: float
    horizon_days: int
    steps: List[str] = field(default_factory=list)
    ranked_options: List[Dict[str, Any]] = field(default_factory=list)
    projection: Dict[str, Any] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)
    disclaimer: str = "Projeção estimada com os dados da plataforma. Não é garantia de lucro."

async def build_investment_plan(
    repo: RateRepository,
    currency: str,
    amount: float,
    horizon_days: int,
) -> InvestmentPlan:
    code = (currency or "BRL").upper()
    horizon_days = max(7, min(365, int(horizon_days)))
    amount = max(0.01, float(amount))

    from backend.api.routes.opportunities import _evaluate_asset

    assets = [await _evaluate_asset(repo, a, amount, horizon_days) for a in assets_for(code)]
    assets.sort(key=lambda i: i["score"], reverse=True)

    plan = InvestmentPlan(currency=code, amount=amount, horizon_days=horizon_days)
    plan.ranked_options = [
        {
            "id": i["id"],
            "name": i["name"],
            "risk": i["risk"],
            "liquidity": i["liquidity"],
            "yield_pct": i["yield_pct"],
            "unit_price": i["unit_price"],
            "minimum": i["minimum"],
            "projected_value": i["projected_value"],
            "projected_profit": i["projected_profit"],
            "projected_pct": i["projected_pct"],
            "quotes_collected": i["quotes_collected"],
        }
        for i in assets[:3]
    ]

    best = assets[0] if assets else None
    if best:
        unit_cost = best["unit_price"] or best["minimum"]
        reachable = unit_cost is None or amount >= float(unit_cost)
        if reachable:
            units = amount / float(unit_cost) if unit_cost else 0.0
            plan.steps.append(
                f"1. Aplique {_fmt_money(amount, code)} em {best['name']} "
                f"({best['yield_pct']}% ao ano, risco {best['risk']}, liquidez {best['liquidity']})."
            )
            if unit_cost and units < 1 and code != "BRL":
                plan.steps.append(
                    f"2. Como a cota custa cerca de {_fmt_money(unit_cost, code)}, compre a fração que a corretora permitir."
                )
        else:
            target_days = _days_to_reach(amount, float(unit_cost), best["yield_pct"])
            wait_note = (
                f"com juros de {best['yield_pct']}% ao ano você atinge o valor em cerca de {target_days} dias"
                if target_days <= 730
                else "o valor ainda está longe do mínimo, então renda enquanto acumula"
            )
            plan.steps.append(
                f"1. {_fmt_money(amount, code)} ainda não compra uma cota de {best['name']} "
                f"(a partir de {_fmt_money(unit_cost, code)}): deixe o valor rendendo em uma conta remunerada "
                f"ou corretora com fracionados; {wait_note}."
            )

    if len(plan.ranked_options) > 1:
        second = plan.ranked_options[1]
        plan.steps.append(
            f"Alternativa: {second['name']} ({second['yield_pct']}% ao ano, risco {second['risk']})."
        )

    projected_value = best["projected_value"] if best else amount
    projected_profit = best["projected_profit"] if best else 0.0
    projected_pct = best["projected_pct"] if best else 0.0
    plan.projection = {
        "amount": round(amount, 2),
        "horizon_days": horizon_days,
        "projected_value": round(projected_value, 2),
        "projected_profit": round(projected_profit, 2),
        "projected_pct": round(projected_pct, 4),
        "best_id": best["id"] if best else None,
    }

    if code != "BRL":
        brl_view = await _compare_in_brl(repo, code, amount, horizon_days)
        plan.notes.append(brl_view)
    plan.notes.append(
        f"Liquidez sugerida: {'diária ou D+1 para prazos curtos' if horizon_days <= 90 else 'vencimento é aceitável para prazos longos'}."
    )
    if best and best["quotes_collected"] > 0:
        plan.notes.append(f"Preço baseado em {best['quotes_collected']} coleta(s) recente(s).")
    return plan

def _days_to_reach(amount: float, target: float, yield_pct: float) -> int:
    if amount <= 0 or target <= amount:
        return 0
    daily = (1.0 + yield_pct / 100.0) ** (1.0 / 365.0) - 1.0
    if daily <= 0:
        return 90
    days = (target / amount - 1.0) / daily
    return max(1, min(3650, int(days) + 1))

def _fmt_profit(value: float, currency: str) -> str:
    decimals = 4 if value != 0 and round(value, 2) == 0 else 2
    symbols = {"BRL": "R$", "USD": "US$", "EUR": "€", "GBP": "£"}
    symbol = symbols.get(currency, "")
    s = f"{value:,.{decimals}f}"
    return f"{symbol} {s}".replace(",", "X").replace(".", ",").replace("X", ".")

async def _compare_in_brl(repo: RateRepository, code: str, amount: float, horizon_days: int) -> str:
    try:
        forecast = await _statistical_forecast(repo, "BRL", code, horizon_days, "auto", 0.95)
        first = forecast["predictions"][0]
        last = forecast["predictions"][-1]
        pct = (last["predicted_rate"] / first["predicted_rate"] - 1) * 100
        brl_now = amount * first["predicted_rate"]
        brl_then = amount * last["predicted_rate"]
        return (
            f"Cenário BRL: {amount:.2f} {code} valem cerca de R$ {brl_now:,.2f} hoje; "
            f"a projeção de câmbio em {horizon_days} dias é {pct:+.2f}%, "
            f"o que daria R$ {brl_then:,.2f} se mantido na moeda. Câmbio varia: parte do ganho pode vir ou ir embora."
        )
    except Exception:
        return "Cenário BRL indisponível para este par no momento."

def _fmt_money(value: float, currency: str) -> str:
    symbols = {"BRL": "R$", "USD": "US$", "EUR": "€", "GBP": "£"}
    symbol = symbols.get(currency, "")
    s = f"{value:,.2f}"
    return f"{symbol} {s}".replace(",", "X").replace(".", ",").replace("X", ".")

def plan_reply(plan: InvestmentPlan) -> str:
    lines = [
        f"Plano para {_fmt_money(plan.amount, plan.currency)} em {plan.horizon_days} dias:",
    ]
    lines.extend(plan.steps)
    projection = plan.projection
    if projection:
        lines.append(
            f"Projeção: {_fmt_money(projection['projected_value'], plan.currency)} "
            f"(+{_fmt_profit(projection['projected_profit'], plan.currency)}, "
            f"{projection['projected_pct']:+.2f}%)."
        )
    for note in plan.notes[:2]:
        lines.append(note)
    lines.append(plan.disclaimer)
    return "\n".join(lines)

async def plan_context_snapshot(repo: RateRepository, currency: str) -> str:
    return await fixed_income_snapshot(currency)

def suggest_plan_horizon(horizon_days: int) -> int:
    return max(30, min(365, horizon_days))

def plan_summary_for_prompt(plan: InvestmentPlan) -> str:
    return plan_reply(plan)
