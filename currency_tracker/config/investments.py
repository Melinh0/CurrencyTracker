"""Catalogo de opcoes de renda passiva por moeda (fonte unica)."""

from typing import Any, Dict, List

BR_PROFILE: Dict[str, Any] = {
    "currency": "BRL",
    "currency_name": "Real Brasileiro",
    "risk_free_rate_name": "CDI / Selic",
    "risk_free_reference_pct": 10.65,
    "deposit_guarantee": "FGC cobre ate R$ 250 mil por CPF e instituicao",
    "summary": (
        "No Brasil existem varias opcoes de risco zero ou garantido que rendem atreladas ao CDI, "
        "com liquidez diaria ou vencimento curto. E a moeda com o maior leque de renda passiva protegida."
    ),
    "wallet_note": (
        "No Brasil o caminho mais simples e pela propria conta bancaria ou plataforma de investimentos: "
        "Tesouro Selic, CDB de liquidez diaria ou fundo DI. Nao precisa de conta no exterior."
    ),
    "instruments": [
        {
            "id": "tesouro-selic",
            "name": "Tesouro Selic (Tesouro Direto)",
            "issuer": "Governo Federal",
            "risk": "zero",
            "yield_basis": "100% do CDI",
            "reference_yield_pct": 10.65,
            "liquidity": "Diaria (resgate em dias uteis)",
            "daily_accrual": True,
            "minimum": "A partir de R$ 30",
            "access": "Qualquer pessoa fisica com CPF",
            "notes": "Titulo publico mais liquido do pais, com oscilacao minima de preco.",
        },
        {
            "id": "cdb-cdi",
            "name": "CDB 100% do CDI",
            "issuer": "Bancos (ate 120% do CDI conforme o emissor)",
            "risk": "zero",
            "yield_basis": "100% a 120% do CDI, coberto pelo FGC",
            "reference_yield_pct": 10.65,
            "liquidity": "Vencimento de 1 a 36 meses; alguns com liquidez diaria",
            "daily_accrual": True,
            "minimum": "A partir de R$ 1 em plataformas digitais",
            "access": "Qualquer pessoa fisica com CPF",
            "notes": "Compare porcentual do CDI, liquidez e a solidez do banco. IR regressivo de 22,5% a 15%.",
        },
        {
            "id": "lca-lci",
            "name": "LCA / LCI (Letras de Credito)",
            "issuer": "Bancos",
            "risk": "zero",
            "yield_basis": "Cerca de 90% a 98% do CDI, isenta de IR",
            "reference_yield_pct": 9.6,
            "liquidity": "Vencimento com carencia minima de 90 dias",
            "daily_accrual": True,
            "minimum": "A partir de R$ 1.000",
            "access": "Qualquer pessoa fisica com CPF",
            "notes": "A isencao de IR costuma compensar o rendimento menor em prazos curtos.",
        },
        {
            "id": "fundo-di",
            "name": "Fundo DI / Renda Fixa Simples",
            "issuer": "Gestoras de bancos e asset managers",
            "risk": "baixo",
            "yield_basis": "CDI liquido de taxa de administracao",
            "reference_yield_pct": 10.5,
            "liquidity": "Resgate em D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "A partir de R$ 100",
            "access": "Qualquer investidor",
            "notes": "Mais pratico para aplicar e resgatar todo dia. Atente a taxa e ao come-cotas semestral.",
        },
        {
            "id": "poupanca",
            "name": "Poupanca",
            "issuer": "Bancos",
            "risk": "zero",
            "yield_basis": "TR mais 0,5% ao mes quando a Selic esta acima de 8,5%",
            "reference_yield_pct": 6.2,
            "liquidity": "Imediata, com credito no aniversario mensal",
            "daily_accrual": False,
            "minimum": "Qualquer valor",
            "access": "Qualquer pessoa fisica com CPF",
            "notes": "Rende menos que o CDI. Use apenas como reserva de emergencia.",
        },
    ],
}

USD_PROFILE: Dict[str, Any] = {
    "currency": "USD",
    "currency_name": "Dólar Americano",
    "risk_free_rate_name": "Fed Funds / Treasury Bills",
    "risk_free_reference_pct": 4.3,
    "deposit_guarantee": "FDIC cobre ate US$ 250 mil por depositante e banco",
    "summary": (
        "Para dolar existe risco zero com liquidez diaria: contas de alto rendimento seguradas pelo FDIC "
        "e Treasury Bills do Tesouro americano com prazos de 4 a 52 semanas."
    ),
    "wallet_note": (
        "Com dolar em carteiras como Revolut, Wise ou contas digitais, o caminho mais simples e transferir "
        "para uma corretora americana ou banco com HYSA e aplicar em T-Bills ou money market fund. "
        "O Treasury Direct aceita apenas residentes dos EUA."
    ),
    "instruments": [
        {
            "id": "us-tbill",
            "name": "US Treasury Bills (T-Bills)",
            "issuer": "Tesouro dos Estados Unidos",
            "risk": "zero",
            "yield_basis": "Taxa definida no leilao, para prazos de 4, 8, 13, 26 ou 52 semanas",
            "reference_yield_pct": 4.3,
            "liquidity": "No vencimento, ou revenda no mercado secundario",
            "daily_accrual": False,
            "minimum": "US$ 100 no leilao (via corretora para nao residentes)",
            "access": "Corretoras internacionais; Treasury Direct e so para residentes",
            "notes": "ETFs de T-Bills como SGOV e BIL dao a mesma exposicao com liquidez diaria.",
        },
        {
            "id": "hysa",
            "name": "Conta poupanca de alto rendimento (HYSA)",
            "issuer": "Bancos com seguracao FDIC (ex.: Ally, Marcus, Discover)",
            "risk": "zero",
            "yield_basis": "Rendimento anual (APY) divulgado diariamente",
            "reference_yield_pct": 4.0,
            "liquidity": "Imediata, com transferencias no mesmo dia",
            "daily_accrual": True,
            "minimum": "De US$ 0 a US$ 100 conforme o banco",
            "access": "Requer conta bancaria nos Estados Unidos",
            "notes": "Rende juros todos os dias e credita mensalmente. Alguns bancos digitais aceitam brasileiros.",
        },
        {
            "id": "us-mmf",
            "name": "Money Market Fund (fundo do mercado monetario)",
            "issuer": "Gestoras como Vanguard, Fidelity e BlackRock",
            "risk": "baixo",
            "yield_basis": "Rendimento dos titulos de curtissimo prazo da carteira",
            "reference_yield_pct": 4.2,
            "liquidity": "Resgate em D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "US$ 1.000 ou uma cota",
            "access": "Corretoras internacionais",
            "notes": "Fundos como VMFXX ou o ETF SGOV sao a forma mais simples de render em dolar sem travar o dinheiro.",
        },
        {
            "id": "us-cd",
            "name": "CD bancario (certificado de deposito)",
            "issuer": "Bancos americanos",
            "risk": "zero",
            "yield_basis": "Taxa fixa definida na aplicacao",
            "reference_yield_pct": 4.1,
            "liquidity": "No vencimento, com multa no resgate antecipado",
            "daily_accrual": False,
            "minimum": "US$ 500 a US$ 1.000",
            "access": "Conta em banco dos Estados Unidos",
            "notes": "Prazos de 3 meses a 5 anos. Quanto maior o prazo, maior a taxa.",
        },
    ],
}

EUR_PROFILE: Dict[str, Any] = {
    "currency": "EUR",
    "currency_name": "Euro",
    "risk_free_rate_name": "Taxa de deposito do BCE / Bunds",
    "risk_free_reference_pct": 2.5,
    "deposit_guarantee": "Fundo de garantia da Uniao Europeia cobre ate 100 mil euros por banco",
    "summary": (
        "Para euro existem varias formas de renda passiva com risco zero ou baixo risco e liquidez curta: "
        "fundos monetarios e ETFs de divida de um dia, depositos a prazo cobertos pelo garantidor europeu "
        "e titulos publicos de curto prazo (Bunds alemaes). Todas rendem por dia aplicado."
    ),
    "wallet_note": (
        "Com euro parado na Revolut: a conta, na maior parte dos paises, nao remunera o saldo em euro. "
        "Para render, transfira o euro para uma corretora que opere ETFs europeus (por exemplo XEON, "
        "um ETF de divida publica de um dia que rende proximo a taxa do BCE) ou para um banco digital "
        "europeu com deposito a prazo. Corretoras como Trade Republic, Scalable Capital, Interactive "
        "Brokers e bancos como N26 e Bunq aceitam residentes de varios paises. Rendimento tipico de 2% "
        "a 3% ao ano com liquidez diaria no caso do ETF monetario."
    ),
    "instruments": [
        {
            "id": "eur-mmf-etf",
            "name": "ETF monetario de divida de 1 dia em EUR (ex.: XEON)",
            "issuer": "Gestoras europeias (Xtrackers, Amundi, iShares)",
            "risk": "baixo",
            "yield_basis": "Taxa do mercado monetario da zona do euro (proximo a taxa do BCE)",
            "reference_yield_pct": 2.6,
            "liquidity": "Compra e venda em dias uteis, como uma acao",
            "daily_accrual": True,
            "minimum": "Uma cota do ETF (cerca de 150 euros)",
            "access": "Corretoras europeias ou internacionais com acesso a ETFs da UE",
            "notes": "A forma mais pratica de render em euro com liquidez diaria, sem travar o dinheiro.",
        },
        {
            "id": "de-bund",
            "name": "Bunds alemaes e titulos publicos de curto prazo",
            "issuer": "Governos da Alemanha e Paises Baixos",
            "risk": "zero",
            "yield_basis": "Taxa definida no leilao ou no mercado secundario",
            "reference_yield_pct": 2.4,
            "liquidity": "No vencimento, ou venda antecipada no secundario",
            "daily_accrual": False,
            "minimum": "Cerca de 1.000 euros por titulo (via corretora)",
            "access": "Corretoras europeias ou internacionais",
            "notes": "Risco soberano dos paises mais fortes da zona do euro, com prazos de 6 meses a 2 anos.",
        },
        {
            "id": "eur-deposito",
            "name": "Deposito a prazo em banco da zona do euro",
            "issuer": "Bancos digitais europeus (ex.: N26, Bunq, Trade Republic)",
            "risk": "zero",
            "yield_basis": "Taxa fixa acordada na abertura, garantida pelo fundo europeu",
            "reference_yield_pct": 2.8,
            "liquidity": "No vencimento, tipicamente de 1 a 24 meses",
            "daily_accrual": False,
            "minimum": "Cerca de 1.000 euros",
            "access": "Conta em banco europeu, alguns aceitam nao residentes",
            "notes": "Protegido ate 100 mil euros por banco. Taxas maiores em bancos menores.",
        },
        {
            "id": "eur-mmf",
            "name": "Fundo monetario (money market fund) em EUR",
            "issuer": "Gestoras europeias",
            "risk": "baixo",
            "yield_basis": "Taxa overnight do mercado monetario europeu",
            "reference_yield_pct": 2.6,
            "liquidity": "Resgate em D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "A partir de 1.000 euros",
            "access": "Corretoras e plataformas europeias",
            "notes": "Alternativa ao ETF para quem prefere fundo a titulo negociado em bolsa.",
        },
        {
            "id": "eur-savings-pocket",
            "name": "Conta poupanca com juros (savings) em EUR",
            "issuer": "Bancos digitais europeus",
            "risk": "zero",
            "yield_basis": "Taxa anual sobre o saldo, dentro do garantidor europeu",
            "reference_yield_pct": 1.8,
            "liquidity": "Resgate imediato ou em poucos dias",
            "daily_accrual": True,
            "minimum": "Qualquer valor",
            "access": "Conta em banco digital que ofereca poupanca remunerada em EUR",
            "notes": "Rende menos que o ETF monetario, mas e a opcao mais simples de operar.",
        },
    ],
}

GBP_PROFILE: Dict[str, Any] = {
    "currency": "GBP",
    "currency_name": "Libra Esterlina",
    "risk_free_rate_name": "Bank Rate / Gilts",
    "risk_free_reference_pct": 4.0,
    "deposit_guarantee": "FSCS cobre ate 85 mil libras por banco",
    "summary": (
        "Para libras ha risco zero em titulos publicos britanicos de curto prazo e em contas poupanca "
        "reguladas pelo FSCS."
    ),
    "wallet_note": (
        "Com libras em carteiras digitais, o caminho e transferir para uma corretora com acesso a Gilts "
        "ou ETFs monetarios em GBP, ou para um banco britanico com conta poupanca remunerada."
    ),
    "instruments": [
        {
            "id": "uk-gilt",
            "name": "Gilts e Treasury Bills do Reino Unido",
            "issuer": "UK Debt Management Office",
            "risk": "zero",
            "yield_basis": "Taxa definida no leilao",
            "reference_yield_pct": 4.0,
            "liquidity": "No vencimento, ou mercado secundario",
            "daily_accrual": False,
            "minimum": "Cerca de 500 libras via corretora",
            "access": "Corretoras com acesso ao mercado britanico",
            "notes": "T-Bills britanicos tem prazos curtos e boa liquidez no secundario.",
        },
        {
            "id": "uk-fixed-deposit",
            "name": "Deposito a prazo e conta poupanca (FSCS)",
            "issuer": "Bancos do Reino Unido",
            "risk": "zero",
            "yield_basis": "Taxa anual (AER) divulgada pelo banco",
            "reference_yield_pct": 4.5,
            "liquidity": "Vencimento de 1 mes a 2 anos; algumas contas com acesso imediato",
            "daily_accrual": False,
            "minimum": "1 libra",
            "access": "Conta em banco britanico",
            "notes": "Contas de acesso imediato rendem menos, mas permitem resgate sem aviso.",
        },
        {
            "id": "gbp-mmf",
            "name": "ETF monetario ou money market fund em GBP",
            "issuer": "Gestoras britanicas e europeias",
            "risk": "baixo",
            "yield_basis": "Taxa overnight do mercado britanico",
            "reference_yield_pct": 4.2,
            "liquidity": "Resgate em D+0 ou D+1",
            "daily_accrual": True,
            "minimum": "Uma cota do ETF",
            "access": "Corretoras europeias",
            "notes": "Forma pratica de render em libras sem travar o dinheiro.",
        },
    ],
}

JPY_PROFILE: Dict[str, Any] = {
    "currency": "JPY",
    "currency_name": "Iene Japonês",
    "risk_free_rate_name": "JGBs e depositos",
    "risk_free_reference_pct": 0.8,
    "deposit_guarantee": "DICJ cobre ate 10 milhoes de ienes por banco",
    "summary": (
        "O iene tem juros historicamente baixos: o ganho principal vem da variacao cambial, "
        "nao do rendimento. Ainda assim ha titulos publicos de curtissimo prazo e fundos monetarios."
    ),
    "wallet_note": (
        "Com ienes em carteira digital, o caminho e uma corretora japonesa ou internacional "
        "com acesso a fundos monetarios (MRF)."
    ),
    "instruments": [
        {
            "id": "jp-tbill",
            "name": "T-Bills do Japao (Financing Bills)",
            "issuer": "Governo do Japao",
            "risk": "zero",
            "yield_basis": "Taxa do leilao semanal",
            "reference_yield_pct": 0.8,
            "liquidity": "No vencimento, de ate 1 ano",
            "daily_accrual": False,
            "minimum": "Cerca de 10 mil ienes via corretora",
            "access": "Corretoras japonesas ou internacionais",
            "notes": "Rendimento pequeno, usado mais como estacionamento de caixa.",
        },
        {
            "id": "jp-mrf",
            "name": "Money Reserve Fund (MRF)",
            "issuer": "Gestoras japonesas",
            "risk": "baixo",
            "yield_basis": "Taxa de curto prazo do mercado japones",
            "reference_yield_pct": 0.6,
            "liquidity": "Resgate no mesmo dia",
            "daily_accrual": True,
            "minimum": "1 iene",
            "access": "Conta em corretora japonesa",
            "notes": "Equivalente ao fundo DI no Japao, com rendimento diario.",
        },
    ],
}

CHF_PROFILE: Dict[str, Any] = {
    "currency": "CHF",
    "currency_name": "Franco Suíço",
    "risk_free_rate_name": "SNB / títulos da Confederação",
    "risk_free_reference_pct": 0.5,
    "deposit_guarantee": "esisuisse cobre ate 100 mil francos por banco",
    "summary": (
        "O franco suiço historicamente rende pouco, e em alguns periodos render menos que zero. "
        "Costuma ser reserva de valor, nao renda passiva."
    ),
    "wallet_note": (
        "Com francos em carteira digital, use uma corretora europeia ou suica com acesso a "
        "fundos monetarios em CHF."
    ),
    "instruments": [
        {
            "id": "ch-bonds",
            "name": "Titulos da Confederacao Suica",
            "issuer": "Confederacao Suica",
            "risk": "zero",
            "yield_basis": "Taxa do leilao publico",
            "reference_yield_pct": 0.5,
            "liquidity": "No vencimento, ou mercado secundario",
            "daily_accrual": False,
            "minimum": "Cerca de 1.000 francos",
            "access": "Corretoras suicas ou internacionais",
            "notes": "Rendimento muito baixo, as vezes negativo.",
        },
        {
            "id": "ch-mmf",
            "name": "Money market fund em CHF",
            "issuer": "Gestoras suicas",
            "risk": "baixo",
            "yield_basis": "SARON, a taxa overnight suica",
            "reference_yield_pct": 0.4,
            "liquidity": "Resgate no mesmo dia",
            "daily_accrual": True,
            "minimum": "1 franco",
            "access": "Corretoras europeias",
            "notes": "Opcao pratica para estacionar francos com liquidez diaria.",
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