import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

import structlog

from backend.api.routes.predictions import _statistical_forecast
from backend.assistant.context_cache import build_chat_context, news_snapshot
from backend.assistant.llm import llm as local_llm
from backend.assistant.planner import build_investment_plan, plan_reply
from backend.assistant.rag import get_rag
from backend.config.settings import get_currency_config, get_settings
from backend.storage.repository import RateRepository

logger = structlog.get_logger()

_EXTRA_ALIASES = {
    "dolar": "USD", "dólar": "USD", "dolar americano": "USD", "dólar americano": "USD",
    "usd": "USD", "dollar": "USD", "dollars": "USD",
    "euro": "EUR", "euros": "EUR", "eur": "EUR",
    "libra": "GBP", "libra esterlina": "GBP", "gbp": "GBP",
    "iene": "JPY", "iene japonês": "JPY", "iene japões": "JPY", "jpy": "JPY", "yen": "JPY",
    "franco": "CHF", "franco suico": "CHF", "franco suíço": "CHF", "chf": "CHF",
    "yuan": "CNY", "yuan chinês": "CNY", "cny": "CNY",
    "rupia": "INR", "rupia indiana": "INR", "inr": "INR",
    "rand": "ZAR", "rand sul-africano": "ZAR", "zar": "ZAR",
    "peso argentino": "ARS", "ars": "ARS",
    "peso chileno": "CLP", "clp": "CLP",
    "peso colombiano": "COP", "cop": "COP",
    "peso mexicano": "MXN", "mxn": "MXN",
    "rublo": "RUB", "rublo russo": "RUB", "rub": "RUB",
    "dolar australiano": "AUD", "aud": "AUD",
    "dolar canadense": "CAD", "cad": "CAD",
    "lira turca": "TRY", "try": "TRY",
    "real": "BRL", "reais": "BRL", "brl": "BRL",
}

def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower().strip()

def _build_alias_map() -> Dict[str, str]:
    aliases = dict(_EXTRA_ALIASES)
    try:
        cfg = get_currency_config()
        for cur in cfg.currencies:
            code = str(cur.get("code", "")).upper()
            name = str(cur.get("name", ""))
            if code and name:
                aliases[_normalize(name)] = code
                aliases[code.lower()] = code
    except Exception as e:
        logger.warning("assistant: não foi possível carregar currencies.yaml", error=str(e))
    return aliases

ALIASES = _build_alias_map()

_NUM = r"\d+(?:[.,]\d+)?(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?"

def parse_number_pt(raw: str) -> float:
    raw = raw.strip()
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    else:
        parts = raw.split(".")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
            raw = raw.replace(".", "")
    return float(raw)

def _quote_alias_pattern(quote: str) -> str:
    q_aliases = [a for a, c in ALIASES.items() if c == quote]
    return "|".join(re.escape(a) for a in q_aliases)

def _find_currency(text: str, base: str = "BRL") -> Optional[str]:
    norm = _normalize(text)
    matches = []
    for alias in sorted(ALIASES, key=len, reverse=True):
        if re.search(r"\b" + re.escape(alias) + r"(?:s|es)?\b", norm):
            matches.append(ALIASES[alias])
    for code in {v for v in ALIASES.values()}:
        if re.search(r"\b" + code.lower() + r"\b", norm):
            matches.append(code)
    non_base = [m for m in matches if m != base.upper()]
    return (non_base or matches or [None])[0]

def _find_amount(text: str, quote: Optional[str]) -> tuple:
    norm = _normalize(text)
    m = re.search(r"(?:r\$|reais?)\s*(" + _NUM + r")", norm) or re.search(
        r"(" + _NUM + r")\s*(?:r\$|reais?)", norm
    )
    if m:
        return parse_number_pt(m.group(1)), False
    if quote:
        pattern = r"(" + _NUM + r")\s*(?:" + _quote_alias_pattern(quote) + r")(?:s|es)?\b"
        m = re.search(pattern, norm)
        if m:
            return parse_number_pt(m.group(1)), True
    if re.search(r"\b(compr\w+|simul\w+|invest\w+)\b", norm):
        m = re.search(r"(" + _NUM + r")", norm)
        if m:
            return parse_number_pt(m.group(1)), False
    return None, False

def _find_horizon(text: str) -> Optional[int]:
    norm = _normalize(text)
    m = re.search(r"(\d+)\s*dias?\b", norm)
    if m:
        return max(1, min(90, int(m.group(1))))
    m = re.search(r"(\d+)\s*semanas?\b", norm)
    if m:
        return max(1, min(90, int(m.group(1)) * 7))
    m = re.search(r"(\d+)\s*mes(?:es)?\b", norm)
    if m:
        return max(1, min(90, int(m.group(1)) * 30))
    if re.search(r"\b(uma|um)\s*semana\b", norm):
        return 7
    if re.search(r"\b(um|uma)\s*mes\b", norm):
        return 30
    if re.search(r"\bamanha\b", norm):
        return 1
    return None

@dataclass
class ParsedMessage:
    intent: str
    quote: Optional[str] = None
    amount: Optional[float] = None
    amount_in_quote: bool = False
    horizon_days: Optional[int] = None
    raw: str = ""

_SIMULATE_RE = re.compile(
    r"\b(compr\w+|simul\w+|invest\w+|vale a pena|quanto (?:eu )?vou ter|"
    r"valoriz\w+|desvaloriz\w+|vender\w+|trocar\w+)\b"
)
_PREDICT_RE = re.compile(
    r"\b(previs\w+|proje\w+|projeç\w+|como (?:vai|fica|está|esta)\w*|vai subir|vai cair|"
    r"tend[êe]ncia|expectativa|projecao|prever|futuro)\b"
)
_GREETING_RE = re.compile(r"\b(oi|ol[aá]|e a[ií]|bom dia|boa tarde|boa noite|hey)\b")
_HELP_RE = re.compile(r"\b(ajuda|help|como funciona|o que voc[eê] faz|comandos|menu)\b")
_CLAIM_RE = re.compile(
    r"(é verdade|eh verdade|sera que|será que|certeza|confirma\w+|"
    r"vai (subir|cair|disparar|explodir|despencar)|meu amigo disse|algu[eé]m disse|rumor)"
)
_INVEST_QUESTION_RE = re.compile(
    r"(renda passiva|rendimento|rendimentos|render|rende[rn]?|cdb|cdi|tesouro|"
    r"poupan[cç]a|t-?bill|money ?market|fundo di|formas de invest|"
    r"investimento\s+(passivo|em|com|de|para)|op[cç][oõ]es de invest|"
    r"onde invest|como invest|posso (ter|receber|ganhar|aplicar)|existe[m]? .*invest)"
)
_PLAN_RE = re.compile(
    r"\b(planej\w+|plano|montar (um )?(plano|carteira)|organizar (minhas|as) (finan\w+|moedas)|"
    r"o que fa[çc]o com|come[çc]ar a invest|pouco dinheiro|micro-?invest\w*|"
    r"aplicar\s+\d|investir\s+\d)\b"
)
_NEWS_RE = re.compile(
    r"\b(not[íi]cia|not[íi]cias|novidade|novidades|mercado hoje|aconteceu|manchete|"
    r"o que est[áa] acontecendo|andamento do mercado)\b"
)

def parse_message(message: str, context: Optional[Dict[str, Any]] = None) -> ParsedMessage:
    text = message or ""
    norm = _normalize(text)
    base = get_settings().base_currency.upper()
    quote = _find_currency(text, base)
    amount, amount_in_quote = _find_amount(text, quote)
    horizon = _find_horizon(text)

    ctx_quote = (context or {}).get("quote")
    ctx_amount = (context or {}).get("amount")

    if _PLAN_RE.search(norm):
        intent = "plan"
    elif _NEWS_RE.search(norm):
        intent = "news"
    elif _INVEST_QUESTION_RE.search(norm):
        intent = "investments"
    elif _SIMULATE_RE.search(norm) or (amount is not None and quote):
        intent = "simulate"
        if quote is None:
            quote = ctx_quote
        if amount is None:
            amount = ctx_amount
            amount_in_quote = bool((context or {}).get("amount_in_quote", False))
    elif _CLAIM_RE.search(norm):
        intent = "claim"
        if quote is None:
            quote = ctx_quote
    elif _PREDICT_RE.search(norm):
        intent = "predict"
        if quote is None:
            quote = ctx_quote
    elif horizon is not None and ctx_quote and amount is None and quote is None:
        intent = "change_horizon"
        quote = ctx_quote
        amount = ctx_amount
        amount_in_quote = bool((context or {}).get("amount_in_quote", False))
    elif _GREETING_RE.search(norm) and len(norm) < 30:
        intent = "greeting"
    elif _HELP_RE.search(norm):
        intent = "help"
    else:
        intent = "fallback"

    return ParsedMessage(
        intent=intent,
        quote=quote,
        amount=amount,
        amount_in_quote=amount_in_quote,
        horizon_days=horizon,
        raw=text,
    )

VERDICT_THRESHOLD_PCT = 0.5

async def _get_current_rate(repo: RateRepository, base: str, quote: str) -> Optional[float]:
    end = datetime.utcnow()
    start = end - timedelta(days=10)
    rates = await repo.get_rates_history(base.upper(), quote.upper(), start, end, limit=50)
    if not rates:
        return None
    latest = max(rates, key=lambda r: r.rate_timestamp)
    return float(latest.rate)

def _fmt_brl(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _fmt_num(value: float, decimals: int = 4) -> str:
    s = f"{value:,.{decimals}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def _fmt_pct(value: float) -> str:
    return f"{value:+.2f}%".replace(".", ",")

async def build_simulation(
    repo: RateRepository,
    base: str,
    quote: str,
    amount: float,
    horizon_days: int,
    amount_in_quote: bool = False,
    confidence_level: float = 0.95,
) -> Dict[str, Any]:
    base = base.upper()
    quote = quote.upper()
    horizon_days = max(1, min(90, int(horizon_days)))

    current_rate = await _get_current_rate(repo, base, quote)
    if current_rate is None:
        raise ValueError(f"Sem cotação atual para {base}/{quote}")

    forecast = await _statistical_forecast(
        repo, base, quote, horizon_days, "auto", confidence_level
    )

    if amount_in_quote:
        units = float(amount)
        invested_base = units * current_rate
    else:
        invested_base = float(amount)
        units = invested_base / current_rate

    predictions = []
    for p in forecast["predictions"]:
        future_value = units * p["predicted_rate"]
        pnl = future_value - invested_base
        pnl_pct = (p["predicted_rate"] / current_rate - 1) * 100
        predictions.append({
            "day": p["day"],
            "date": p["date"],
            "predicted_rate": p["predicted_rate"],
            "lower_bound": p["lower_bound"],
            "upper_bound": p["upper_bound"],
            "future_value": round(future_value, 6),
            "future_value_lower": round(units * p["lower_bound"], 6),
            "future_value_upper": round(units * p["upper_bound"], 6),
            "pnl": round(pnl, 6),
            "pnl_pct": round(pnl_pct, 6),
        })

    final = predictions[-1]
    pnl_pct = final["pnl_pct"]
    if pnl_pct > VERDICT_THRESHOLD_PCT:
        verdict = "valoriza"
    elif pnl_pct < -VERDICT_THRESHOLD_PCT:
        verdict = "desvaloriza"
    else:
        verdict = "estavel"

    return {
        "base": base,
        "quote": quote,
        "amount": round(float(amount), 6),
        "amount_in_quote": amount_in_quote,
        "invested_base": round(invested_base, 6),
        "units": round(units, 8),
        "current_rate": round(current_rate, 8),
        "horizon_days": horizon_days,
        "confidence_level": confidence_level,
        "model": forecast["model"],
        "generated_at": forecast["generated_at"],
        "predictions": predictions,
        "final": {
            "day": final["day"],
            "date": final["date"],
            "predicted_rate": final["predicted_rate"],
            "predicted_rate_lower": final["lower_bound"],
            "predicted_rate_upper": final["upper_bound"],
            "future_value": final["future_value"],
            "future_value_lower": final["future_value_lower"],
            "future_value_upper": final["future_value_upper"],
            "pnl": final["pnl"],
            "pnl_pct": final["pnl_pct"],
            "verdict": verdict,
        },
    }

def _simulation_reply(sim: Dict[str, Any]) -> str:
    base, quote = sim["base"], sim["quote"]
    f = sim["final"]
    if sim["amount_in_quote"]:
        compra_txt = (
            f"compra de {_fmt_num(sim['amount'], 4)} {quote} "
            f"(equivalente a {_fmt_brl(sim['invested_base'])} aplicados)"
        )
    else:
        compra_txt = (
            f"compra de {_fmt_brl(sim['invested_base'])} em {quote} "
            f"(≈ {_fmt_num(sim['units'], 4)} {quote})"
        )

    verdict_txt = {
        "valoriza": "📈 Tende a valorizar",
        "desvaloriza": "📉 Tende a desvalorizar",
        "estavel": "➖ Tende a ficar estável",
    }[f["verdict"]]

    date_br = datetime.fromisoformat(f["date"]).strftime("%d/%m/%Y")

    return (
        f"Simulação: {compra_txt}, à taxa de {_fmt_num(sim['current_rate'])} {base}/{quote}.\n"
        f"Em {sim['horizon_days']} dias ({date_br}): {verdict_txt} ({_fmt_pct(f['pnl_pct'])}), "
        f"valendo {_fmt_brl(f['future_value'])} (resultado de {_fmt_brl(f['pnl'])}).\n"
        f"Faixa de {int(sim['confidence_level']*100)}%: {_fmt_brl(f['future_value_lower'])} a "
        f"{_fmt_brl(f['future_value_upper'])}."
    )

def _investments_reply(profile: Dict[str, Any]) -> str:
    lines = [f"Opções de renda passiva em {profile['currency']}:"]
    for item in profile["instruments"]:
        lines.append(
            f"• {item['name']}: cerca de {item['reference_yield_pct']:.2f}% ao ano, "
            f"liquidez {item['liquidity'].lower()}."
        )
    lines.append("Veja a página Renda Passiva para comparar e simular.")
    return "\n".join(lines)

def _prediction_reply(base: str, quote: str, forecast: Dict[str, Any]) -> str:
    preds = forecast["predictions"]
    first, last = preds[0], preds[-1]
    pct = (last["predicted_rate"] / first["predicted_rate"] - 1) * 100
    direcao = "subir" if pct > 0 else "cair" if pct < 0 else "ficar estável"
    date_br = datetime.fromisoformat(last["date"]).strftime("%d/%m/%Y")
    return (
        f"Em {forecast['horizon_days']} dias, {base}/{quote} tende a {direcao} ({_fmt_pct(pct)}), "
        f"chegando a cerca de {_fmt_num(last['predicted_rate'])} em {date_br}. "
        f"Quer simular um valor nesse cenário?"
    )

_HELP_TEXT = (
    "Posso ajudar com câmbio. Experimente:\n"
    "• \"Comprei R$ 1.000 em dólar. Vai valorizar em 7 dias?\"\n"
    "• \"Simule 500 euros para 30 dias\"\n"
    "• \"Previsão do euro para 14 dias\"\n"
    "• \"Renda passiva em euro\"\n"
    "Depois de uma simulação, diga \"e em 30 dias?\" para mudar o horizonte."
)

async def _live_context(repo: RateRepository, base: str) -> str:
    lines = []
    try:
        total = await repo.count_rates()
        lines.append(f"Dados armazenados no banco local: {total} cotações coletadas.")
    except Exception:
        pass
    for quote in ("USD", "EUR", "GBP"):
        try:
            rate = await repo.get_latest_rate(base, quote)
            if rate:
                lines.append(
                    f"Cotação mais recente de {base}/{quote}: {_fmt_num(float(rate.rate), 4)} "
                    f"em {rate.rate_timestamp.strftime('%d/%m/%Y %H:%M')}."
                )
        except Exception:
            pass
    return "\n".join(lines)

_DECISION_HINTS = (
    "risco", "câmbio", "cambio", "manter saldo", "rendimento", "investir",
    "moeda estrangeira", "conversão", "conversao",
)

def _pick_decision_hit(hits: list) -> list:
    for hit in hits:
        text = _normalize(hit.get("title", "") + " " + hit.get("text", ""))
        if any(h in text for h in _DECISION_HINTS):
            return [hit]
    return hits[:1]

def _rag_direct_reply(hits: list) -> str:
    parts = [hits[0]["text"]]
    parts.append("Posso simular um valor ou projetar uma moeda, se quiser.")
    return "\n".join(parts)

_NUM_RE = re.compile(r"\d+(?:[.,]\d+)+")
_FUTURE_CLAIM_RE = re.compile(
    r"\b(vai (subir|cair|disparar|explodir|bater|chegar|valorizar|desvalorizar|cair)|"
    r"cen[áa]rio de (alta|baixa|valoriza\w+|desvaloriza\w+)|"
    r"est[áa] em (alta|queda|baixa|movimento)|est[áa] se movendo|"
    r"mercado (est[áa] )?(em alta|em queda|se movendo)|"
    r"vai bater|vai chegar|bate\s+\d)",
    re.IGNORECASE,
)
_DIRECT_ADVICE_RE = re.compile(
    r"\b(é melhor|e melhor|melhor (trazer|comprar|vender|manter|esperar|sacar)|"
    r"deveria (trazer|comprar|vender|manter|esperar)|recomendo (trazer|comprar|vender|manter|esperar))",
    re.IGNORECASE,
)
_DECISION_RE = re.compile(
    r"\b(devo (trazer|manter|vender|sacar|esperar|comprar)|vale a pena (trazer|manter|vender|esperar)|"
    r"dinheiro guardado|guardado em|guardando|trazer para o brasil|manter (l[áa]|no exterior)|"
    r"sacar (meu|minhas)|vender (meu|minhas) (d[óo]lar|euro|moeda))",
    re.IGNORECASE,
)

def _llm_reply_grounded(reply: str, message: str, extra_context: str) -> bool:
    if not reply:
        return False
    allowed = set(_NUM_RE.findall(message or "")) | set(_NUM_RE.findall(extra_context or ""))
    for n in _NUM_RE.findall(reply):
        if n not in allowed:
            return False
    if _FUTURE_CLAIM_RE.search(reply):
        return False
    if _DIRECT_ADVICE_RE.search(reply):
        return False
    return True

async def _load_history(repo: RateRepository, session_id: Optional[str]) -> list:
    if not session_id:
        return []
    try:
        msgs = await repo.get_session_messages(session_id, limit=12)
        return [
            {"role": m.role, "content": m.content}
            for m in msgs
            if m.role in ("user", "assistant") and m.content
        ]
    except Exception as e:
        logger.warning("assistant: não foi possível ler histórico da sessão", error=str(e))
        return []

async def handle_chat(
    message: str,
    context: Optional[Dict[str, Any]],
    repo: RateRepository,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    settings = get_settings()
    base = settings.base_currency.upper()
    parsed = parse_message(message, context)

    suggestions = [
        "Comprei R$ 1.000 em dólar. Vai valorizar em 7 dias?",
        "Simule R$ 500 em euro para 30 dias",
        "Previsão do iene para 14 dias",
    ]

    try:
        if parsed.intent == "plan":
            plan_currency = parsed.quote or (context or {}).get("quote") or "BRL"
            plan_amount = parsed.amount or (context or {}).get("amount") or 0
            if not plan_amount or plan_amount <= 0:
                return {
                    "reply": "Quanto você quer investir? Ex.: \"plano com 1 euro\" ou \"plano com 50 reais\".",
                    "intent": "plan",
                    "suggestions": ["Plano com 1 euro", "Plano com 1 dólar", "Plano com 50 reais"],
                }
            horizon = parsed.horizon_days or 90
            plan = await build_investment_plan(repo, plan_currency, plan_amount, horizon)
            return {
                "reply": plan_reply(plan),
                "intent": "plan",
                "plan": {
                    "currency": plan.currency,
                    "amount": plan.amount,
                    "horizon_days": plan.horizon_days,
                    "steps": plan.steps,
                    "ranked_options": plan.ranked_options,
                    "projection": plan.projection,
                    "notes": plan.notes,
                    "disclaimer": plan.disclaimer,
                },
                "context": {"quote": plan.currency, "amount": plan.amount},
                "suggestions": [
                    f"Simular R$ 1.000 em {plan.currency} para 30 dias",
                    "Plano com 1 dólar",
                    "Ajuda",
                ],
            }

        if parsed.intent == "news":
            snapshot = await news_snapshot(repo, parsed.quote)
            return {
                "reply": snapshot,
                "intent": "news",
                "suggestions": ["Previsão do dólar para 7 dias", "Plano com 50 reais", "Ajuda"],
            }

        if parsed.intent == "investments":
            from backend.config.investments import get_profile as get_investment_profile

            code = parsed.quote or get_settings().base_currency.upper()
            profile = get_investment_profile(code)
            return {
                "reply": _investments_reply(profile),
                "intent": "investments",
                "suggestions": [
                    f"Simular R$ 5.000 em {profile['currency']} para 30 dias",
                    f"Qual a previsão do {profile['currency']} para 7 dias?",
                    "Comparar investimentos em euro e dolar",
                ],
            }

        if parsed.intent in ("simulate", "change_horizon"):
            if not parsed.quote:
                return {
                    "reply": "Em qual moeda você quer simular a compra? Ex.: dólar, euro, libra, iene…",
                    "intent": parsed.intent,
                    "suggestions": ["Simular compra em dólar (USD)", "Simular compra em euro (EUR)"],
                }
            if not parsed.amount or parsed.amount <= 0:
                return {
                    "reply": f"Qual valor você aplicaria em {parsed.quote}? Ex.: \"R$ 2.000 em {parsed.quote.lower()}\".",
                    "intent": parsed.intent,
                    "suggestions": [f"Simular R$ 1.000 em {parsed.quote}", f"Simular R$ 5.000 em {parsed.quote}"],
                }
            horizon = parsed.horizon_days or 7
            sim = await build_simulation(
                repo,
                base,
                parsed.quote,
                parsed.amount,
                horizon,
                amount_in_quote=parsed.amount_in_quote,
            )
            ctx = {
                "quote": parsed.quote,
                "amount": parsed.amount,
                "amount_in_quote": parsed.amount_in_quote,
                "base": base,
            }
            horizon_opts = [h for h in (1, 3, 7, 14, 30, 60, 90) if h != horizon]
            suggestions = [f"E em {h} dias?" for h in horizon_opts[:4]] + [
                f"Simular outra moeda",
                f"Previsão de {parsed.quote} para 30 dias",
            ]
            return {
                "reply": _simulation_reply(sim),
                "intent": "simulate",
                "simulation": sim,
                "context": ctx,
                "horizon_options": horizon_opts,
                "suggestions": suggestions,
            }

        if parsed.intent == "predict":
            if not parsed.quote:
                return {
                    "reply": "De qual moeda você quer a previsão? Ex.: dólar, euro, libra…",
                    "intent": parsed.intent,
                    "suggestions": ["Previsão do dólar para 7 dias", "Previsão do euro para 30 dias"],
                }
            horizon = parsed.horizon_days or 7
            forecast = await _statistical_forecast(repo, base, parsed.quote, horizon, "auto")
            return {
                "reply": _prediction_reply(base, parsed.quote, forecast),
                "intent": "predict",
                "prediction": forecast,
                "context": {"quote": parsed.quote, "base": base},
                "suggestions": [
                    f"Simular compra de R$ 1.000 em {parsed.quote} em {horizon} dias",
                    f"E em 30 dias?",
                ],
            }

        if parsed.intent == "claim":
            quote = parsed.quote or (context or {}).get("quote") or "USD"
            horizon = parsed.horizon_days or 7
            try:
                forecast = await _statistical_forecast(repo, base, quote, horizon, "auto", 0.95)
                first, last = forecast["predictions"][0], forecast["predictions"][-1]
                pct = (last["predicted_rate"] / first["predicted_rate"] - 1) * 100
                date_br = datetime.fromisoformat(last["date"]).strftime("%d/%m/%Y")
                reply = (
                    f"Ninguém pode garantir isso. A projeção para {base}/{quote} em {horizon} dias é de "
                    f"{pct:+.2f}%, chegando a cerca de {_fmt_num(last['predicted_rate'])} em {date_br}, "
                    f"com faixa de 95% entre {_fmt_num(last['lower_bound'])} e {_fmt_num(last['upper_bound'])}. "
                    f"É uma estimativa, não uma certeza."
                )
                return {
                    "reply": reply,
                    "intent": "claim",
                    "prediction": forecast,
                    "context": {"quote": quote, "base": base},
                    "suggestions": [
                        f"Simular R$ 1.000 em {quote} para {horizon} dias",
                        f"Previsão do {quote} para 30 dias",
                        "Ajuda",
                    ],
                }
            except Exception as e:
                return {
                    "reply": "Não dá para garantir nada sobre o futuro do câmbio: previsões são estimativas "
                             "com intervalo de confiança, não certezas. Quer ver a projeção atual de alguma moeda?",
                    "intent": "claim",
                    "suggestions": ["Previsão do dólar para 7 dias", "Ajuda"],
                }

        if parsed.intent in ("greeting", "help", "fallback"):
            rag = get_rag()
            hits = rag.retrieve(message)
            rag_context = rag.context_for(message)
            live = await build_chat_context(repo, message, parsed.quote)
            extra_context = "\n\n".join(part for part in (rag_context, live) if part)
            if _DECISION_RE.search(message or "") and hits and hits[0]["score"] >= rag.min_score:
                chosen = _pick_decision_hit(hits)
                return {
                    "reply": _rag_direct_reply(chosen),
                    "intent": parsed.intent,
                    "suggestions": suggestions,
                    "sources": [h["title"] for h in chosen],
                }
            history = await _load_history(repo, session_id)
            llm_reply = await local_llm.complete(message, extra_context=extra_context, history=history)
            if llm_reply and _llm_reply_grounded(llm_reply, message, extra_context):
                return {
                    "reply": llm_reply,
                    "intent": parsed.intent,
                    "suggestions": suggestions,
                    "llm_model": local_llm.model,
                    "sources": [h["title"] for h in hits],
                }
            if llm_reply:
                logger.info("assistant: resposta do LLM descartada (não fundamentada)", preview=llm_reply[:120])
            if parsed.intent == "fallback" and hits and hits[0]["score"] >= rag.min_score * 1.5:
                return {
                    "reply": _rag_direct_reply(hits),
                    "intent": parsed.intent,
                    "suggestions": suggestions,
                    "sources": [h["title"] for h in hits],
                }

        if parsed.intent == "greeting":
            return {
                "reply": "Olá! 👋 Posso simular um valor em outra moeda e mostrar a tendência em reais. "
                         "O que você quer simular?",
                "intent": "greeting",
                "suggestions": suggestions,
            }

        if parsed.intent == "help":
            return {"reply": _HELP_TEXT, "intent": "help", "suggestions": suggestions}

        return {
            "reply": "Ainda não sei responder essa pergunta. Posso ajudar com cotações, previsões "
                     "e simulações. Tente: \"Simule R$ 1.000 em dólar para 7 dias\".",
            "intent": "fallback",
            "suggestions": suggestions,
        }
    except ValueError as e:
        return {
            "reply": f"Não consegui simular: {e}. Verifique se há dados para esse par de moedas.",
            "intent": parsed.intent,
            "suggestions": suggestions,
        }
    except Exception as e:
        logger.exception("assistant chat error", error=str(e))
        return {
            "reply": "Não consegui processar agora. Tente de novo em instantes ou peça \"ajuda\" "
                     "para ver exemplos do que posso fazer.",
            "intent": "error",
            "suggestions": suggestions,
        }
