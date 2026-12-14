"""Catálogo de opções de renda passiva por moeda (fonte única)."""

from typing import Any, Dict, List

BR_PROFILE: Dict[str, Any] = {
    "currency": "BRL",
    "currency_name": "Real Brasileiro",
    "risk_free_rate_name": "CDI",
    "risk_free_reference_pct": 10.65,
    "deposit_guarantee": "FGC cobre até R$ 250 mil por CPF",
    "summary": "Renda fixa com liquidez diária e proteção do Governo ou do FGC.",
    "wallet_note": "Aplique pelo seu banco ou plataforma de investimentos. Não precisa de conta no exterior.",
    "instruments": [
        {
            "id": "tesouro-selic",
            "name": "Tesouro Selic",
            "issuer": "Governo Federal",
            "risk": "zero",
            "yield_basis": "100% do CDI",
            "reference_yield_pct": 10.65,
            "liquidity": "Resgate em dias úteis",
            "daily_accrual": True,
            "minimum": "R$ 30",
            "access": "CPF",
        },
        {
            "id": "cdb-cdi",
            "name": "CDB 100% do CDI",
            "issuer": "Bancos",
            "risk": "zero",
            "yield_basis": "100% a 120% do CDI, com FGC",
            "reference_yield_pct": 10.65,
            "liquidity": "Vencimento de 1 a 36 meses",
            "daily_accrual": True,
            "minimum": "R$ 1",
            "access": "CPF",
        },
        {
            "id": "lca-lci",
            "name": "LCA e LCI",
            "issuer": "Bancos",
            "risk": "zero",
            "yield_basis": "90% a 98% do CDI, isenta de IR",
            "reference_yield_pct": 9.6,
            "liquidity": "Carência de 90 dias",
            "daily_accrual": True,
            "minimum": "R$ 1.000",
            "access": "CPF",
        },
        {
            "id": "fundo-di",
            "name": "Fundo DI",
            "issuer": "Gestoras",
            "risk": "baixo",
            "yield_basis": "CDI menos taxa de administração",
            "reference_yield_pct": 10.5,
            "liquidity": "D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "R$ 100",
            "access": "Qualquer investidor",
        },
        {
            "id": "poupanca",
            "name": "Poupança",
            "issuer": "Bancos",
            "risk": "zero",
            "yield_basis": "TR mais 0,5% ao mês",
            "reference_yield_pct": 6.2,
            "liquidity": "Imediata",
            "daily_accrual": False,
            "minimum": "Qualquer valor",
            "access": "CPF",
        },
    ],
}

USD_PROFILE: Dict[str, Any] = {
    "currency": "USD",
    "currency_name": "Dólar americano",
    "risk_free_rate_name": "Treasury Bills",
    "risk_free_reference_pct": 4.3,
    "deposit_guarantee": "FDIC cobre até US$ 250 mil",
    "summary": "Risco zero com liquidez diária em contas seguradas e títulos do Tesouro.",
    "wallet_note": "Transfira o dólar para uma corretora americana ou banco com HYSA. O Treasury Direct aceita só residentes.",
    "instruments": [
        {
            "id": "us-tbill",
            "name": "Treasury Bills (T-Bills)",
            "issuer": "Tesouro dos EUA",
            "risk": "zero",
            "yield_basis": "Taxa do leilão, de 4 a 52 semanas",
            "reference_yield_pct": 4.3,
            "liquidity": "No vencimento",
            "daily_accrual": False,
            "minimum": "US$ 100",
            "access": "Corretora internacional",
        },
        {
            "id": "hysa",
            "name": "Conta de alto rendimento (HYSA)",
            "issuer": "Bancos com FDIC",
            "risk": "zero",
            "yield_basis": "Rendimento anual divulgado pelo banco",
            "reference_yield_pct": 4.0,
            "liquidity": "Imediata",
            "daily_accrual": True,
            "minimum": "US$ 100",
            "access": "Conta nos EUA",
        },
        {
            "id": "us-mmf",
            "name": "Money Market Fund",
            "issuer": "Vanguard, Fidelity e outras",
            "risk": "baixo",
            "yield_basis": "Títulos de curtíssimo prazo",
            "reference_yield_pct": 4.2,
            "liquidity": "D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "US$ 1.000",
            "access": "Corretora internacional",
        },
        {
            "id": "us-cd",
            "name": "CD bancário",
            "issuer": "Bancos americanos",
            "risk": "zero",
            "yield_basis": "Taxa fixa na aplicação",
            "reference_yield_pct": 4.1,
            "liquidity": "No vencimento",
            "daily_accrual": False,
            "minimum": "US$ 500",
            "access": "Conta nos EUA",
        },
    ],
}

EUR_PROFILE: Dict[str, Any] = {
    "currency": "EUR",
    "currency_name": "Euro",
    "risk_free_rate_name": "Taxa do BCE",
    "risk_free_reference_pct": 2.5,
    "deposit_guarantee": "União Europeia cobre até 100 mil euros",
    "summary": "Risco zero ou baixo risco com liquidez curta: ETFs monetários, depósitos a prazo e títulos públicos.",
    "wallet_note": "A Revolut não remunera saldo em euro na maioria dos países. Transfira para uma corretora de ETFs europeus ou um banco digital europeu.",
    "instruments": [
        {
            "id": "eur-mmf-etf",
            "name": "ETF monetário de 1 dia (XEON)",
            "issuer": "Xtrackers, Amuni e outras",
            "risk": "baixo",
            "yield_basis": "Taxa do BCE",
            "reference_yield_pct": 2.6,
            "liquidity": "Compra e venda em dias úteis",
            "daily_accrual": True,
            "minimum": "1 cota, cerca de 150 euros",
            "access": "Corretora europeia",
        },
        {
            "id": "de-bund",
            "name": "Bunds alemães",
            "issuer": "Governo da Alemanha",
            "risk": "zero",
            "yield_basis": "Taxa do leilão",
            "reference_yield_pct": 2.4,
            "liquidity": "No vencimento",
            "daily_accrual": False,
            "minimum": "1.000 euros",
            "access": "Corretora europeia",
        },
        {
            "id": "eur-deposito",
            "name": "Depósito a prazo",
            "issuer": "Bancos digitais europeus",
            "risk": "zero",
            "yield_basis": "Taxa fixa, com garantia europeia",
            "reference_yield_pct": 2.8,
            "liquidity": "Vencimento de 1 a 24 meses",
            "daily_accrual": False,
            "minimum": "1.000 euros",
            "access": "Banco europeu",
        },
        {
            "id": "eur-mmf",
            "name": "Fundo monetário em EUR",
            "issuer": "Gestoras europeias",
            "risk": "baixo",
            "yield_basis": "Taxa overnight europeia",
            "reference_yield_pct": 2.6,
            "liquidity": "D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "1.000 euros",
            "access": "Corretora europeia",
        },
        {
            "id": "eur-savings-pocket",
            "name": "Conta poupança em EUR",
            "issuer": "Bancos digitais europeus",
            "risk": "zero",
            "yield_basis": "Taxa anual sobre o saldo",
            "reference_yield_pct": 1.8,
            "liquidity": "Imediata",
            "daily_accrual": True,
            "minimum": "Qualquer valor",
            "access": "Banco europeu",
        },
    ],
}

GBP_PROFILE: Dict[str, Any] = {
    "currency": "GBP",
    "currency_name": "Libra esterlina",
    "risk_free_rate_name": "Gilts",
    "risk_free_reference_pct": 4.0,
    "deposit_guarantee": "FSCS cobre até 85 mil libras",
    "summary": "Risco zero em títulos públicos britânicos e contas poupança reguladas.",
    "wallet_note": "Transfira a libra para uma corretora com acesso a Gilts ou para um banco britânico.",
    "instruments": [
        {
            "id": "uk-gilt",
            "name": "Gilts e T-Bills do Reino Unido",
            "issuer": "Governo do Reino Unido",
            "risk": "zero",
            "yield_basis": "Taxa do leilão",
            "reference_yield_pct": 4.0,
            "liquidity": "No vencimento",
            "daily_accrual": False,
            "minimum": "500 libras",
            "access": "Corretora internacional",
        },
        {
            "id": "uk-fixed-deposit",
            "name": "Depósito a prazo",
            "issuer": "Bancos do Reino Unido",
            "risk": "zero",
            "yield_basis": "Taxa anual do banco",
            "reference_yield_pct": 4.5,
            "liquidity": "Vencimento de 1 mês a 2 anos",
            "daily_accrual": False,
            "minimum": "1 libra",
            "access": "Banco britânico",
        },
        {
            "id": "gbp-mmf",
            "name": "ETF monetário em GBP",
            "issuer": "Gestoras europeias",
            "risk": "baixo",
            "yield_basis": "Taxa overnight britânica",
            "reference_yield_pct": 4.2,
            "liquidity": "D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "1 cota",
            "access": "Corretora europeia",
        },
    ],
}

JPY_PROFILE: Dict[str, Any] = {
    "currency": "JPY",
    "currency_name": "Iene japonês",
    "risk_free_rate_name": "JGBs",
    "risk_free_reference_pct": 0.8,
    "deposit_guarantee": "DICJ cobre até 10 milhões de ienes",
    "summary": "Juros baixos: o ganho vem da variação cambial, não do rendimento.",
    "wallet_note": "Use uma corretora japonesa ou internacional com fundos monetários.",
    "instruments": [
        {
            "id": "jp-tbill",
            "name": "T-Bills do Japão",
            "issuer": "Governo do Japão",
            "risk": "zero",
            "yield_basis": "Taxa do leilão semanal",
            "reference_yield_pct": 0.8,
            "liquidity": "No vencimento",
            "daily_accrual": False,
            "minimum": "10 mil ienes",
            "access": "Corretora japonesa",
        },
        {
            "id": "jp-mrf",
            "name": "Fundo monetário (MRF)",
            "issuer": "Gestoras japonesas",
            "risk": "baixo",
            "yield_basis": "Taxa de curto prazo do Japão",
            "reference_yield_pct": 0.6,
            "liquidity": "Mesmo dia",
            "daily_accrual": True,
            "minimum": "1 iene",
            "access": "Corretora japonesa",
        },
    ],
}

CHF_PROFILE: Dict[str, Any] = {
    "currency": "CHF",
    "currency_name": "Franco suíço",
    "risk_free_rate_name": "Títulos da Confederação",
    "risk_free_reference_pct": 0.5,
    "deposit_guarantee": "esisuisse cobre até 100 mil francos",
    "summary": "Rende pouco e às vezes menos que zero. É reserva de valor, não renda passiva.",
    "wallet_note": "Use uma corretora europeia ou suíça com fundos monetários em CHF.",
    "instruments": [
        {
            "id": "ch-bonds",
            "name": "Títulos da Confederação",
            "issuer": "Governo da Suíça",
            "risk": "zero",
            "yield_basis": "Taxa do leilão",
            "reference_yield_pct": 0.5,
            "liquidity": "No vencimento",
            "daily_accrual": False,
            "minimum": "1.000 francos",
            "access": "Corretora suíça",
        },
        {
            "id": "ch-mmf",
            "name": "Fundo monetário em CHF",
            "issuer": "Gestoras suíças",
            "risk": "baixo",
            "yield_basis": "SARON, taxa overnight suíça",
            "reference_yield_pct": 0.4,
            "liquidity": "Mesmo dia",
            "daily_accrual": True,
            "minimum": "1 franco",
            "access": "Corretora europeia",
        },
    ],
}

PROFILES: List[Dict[str, Any]] = [
    BR_PROFILE, USD_PROFILE, EUR_PROFILE, GBP_PROFILE, JPY_PROFILE, CHF_PROFILE,
]


def list_profiles() -> List[Dict[str, Any]]:
    return [
        {
            "currency": p["currency"],
            "currency_name": p["currency_name"],
            "risk_free_rate_name": p["risk_free_rate_name"],
            "risk_free_reference_pct": p["risk_free_reference_pct"],
            "instrument_count": len(p["instruments"]),
        }
        for p in PROFILES
    ]


def get_profile(currency: str) -> Dict[str, Any]:
    code = (currency or "").upper()
    for profile in PROFILES:
        if profile["currency"] == code:
            return profile
    return BR_PROFILE


def simulate(profile: Dict[str, Any], instrument_id: str, amount: float, days: int) -> Dict[str, float]:
    instrument = next(
        (i for i in profile["instruments"] if i["id"] == instrument_id),
        profile["instruments"][0],
    )
    annual = instrument["reference_yield_pct"] / 100.0
    if instrument["daily_accrual"]:
        final_value = amount * pow(1 + annual / 365, max(days, 0))
    else:
        final_value = amount * (1 + annual * max(days, 0) / 365)
    gain = final_value - amount
    effective_pct = (gain / amount * 100) if amount else 0.0
    return {
        "final_value": final_value,
        "gain": gain,
        "effective_pct": effective_pct,
        "annual_pct": instrument["reference_yield_pct"],
        "daily_accrual": float(instrument["daily_accrual"]),
        "days": float(days),
        "instrument_id": instrument["id"],
        "instrument_name": instrument["name"],
    }