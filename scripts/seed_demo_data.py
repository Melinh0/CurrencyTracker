# ============================================
# CurrencyTracker - Seed de dados demo (SQLite)
# ============================================
# Popula o banco local com moedas, uma fonte e ~365 dias de histórico
# sintético (random walk) para todos os pares BRL/<moeda>.

import asyncio
import math
import random
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import delete

from currency_tracker.config.settings import get_settings, get_currency_config
from currency_tracker.storage.repository import RateRepository
from currency_tracker.storage.models import (
    ExchangeRate, Alert, ModelRegistry, RateTypeEnum,
)

# Taxas aproximadas de referência (BRL por 1 unidade da moeda)
BASE_RATES = {
    "USD": 5.40, "EUR": 5.85, "GBP": 6.80, "JPY": 0.036, "RUB": 0.060,
    "ARS": 0.0062, "CLP": 0.0058, "COP": 0.0013, "MXN": 0.31, "CNY": 0.75,
    "INR": 0.065, "ZAR": 0.29, "AUD": 3.55, "CAD": 3.90, "CHF": 6.10, "TRY": 0.155,
}

# Volatilidade diária (desvio padrão do retorno)
VOLATILITY = {
    "USD": 0.006, "EUR": 0.006, "GBP": 0.007, "JPY": 0.007, "RUB": 0.012,
    "ARS": 0.015, "CLP": 0.009, "COP": 0.009, "MXN": 0.008, "CNY": 0.005,
    "INR": 0.005, "ZAR": 0.010, "AUD": 0.007, "CAD": 0.006, "CHF": 0.006, "TRY": 0.011,
}

DAYS = 365


async def main():
    random.seed(42)
    settings = get_settings()
    print(f"Banco: {settings.database.url}")

    repo = RateRepository()
    await repo.initialize()

    # Limpa dados anteriores para seed idempotente
    async with repo.session() as session:
        await session.execute(delete(ExchangeRate))
        await session.execute(delete(Alert))
        await session.execute(delete(ModelRegistry))
    print("Tabelas limpas (exchange_rates, alerts, model_registry)")

    cc = get_currency_config()

    # Moeda base
    brl = await repo.upsert_currency(
        "BRL", "Real Brasileiro", symbol="R$", symbol_native="R$",
        is_base=True, category="base", priority="high", decimal_places=2,
    )
    print(f"Base: BRL (id={brl.id})")

    # Moedas rastreadas a partir do currencies.yaml
    quote_ids = {}
    for c in cc.currencies:
        code = c["code"].upper()
        cur = await repo.upsert_currency(
            code, c.get("name", code),
            symbol=c.get("symbol"), symbol_native=c.get("symbol_native"),
            decimal_places=c.get("decimal_places", 4),
            category=c.get("category"), priority=c.get("priority"),
        )
        quote_ids[code] = cur.id
    print(f"Moedas: {sorted(quote_ids)}")

    # Fonte demo
    source = await repo.upsert_source(
        "awesomeapi", "AwesomeAPI (demo)",
        base_url="https://economia.awesomeapi.com.br", priority=1,
    )

    # Histórico sintético: random walk diário voltando para a média.
    # Termina ontem ao meio-dia para nenhum ponto ficar no futuro.
    now = datetime.utcnow()
    end = (now - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
    if end > now:
        end = now
    start = end - timedelta(days=DAYS)

    total = 0
    async with repo.session() as session:
        for code, ref in BASE_RATES.items():
            if code not in quote_ids:
                continue
            vol = VOLATILITY.get(code, 0.008)
            price = ref * random.uniform(0.94, 1.02)
            ts = start
            while ts <= end:
                # random walk com leve reversão à média + sazonalidade semanal
                shock = random.gauss(0.0, vol)
                reversion = -0.02 * (math.log(price / ref))
                season = 0.0012 * math.sin(2 * math.pi * ts.weekday() / 7)
                price = price * math.exp(shock + reversion + season)
                price = max(price, ref * 0.5)  # piso de segurança

                spread_pct = random.uniform(0.18, 0.75)
                half = spread_pct / 200.0
                bid = price * (1 - half)
                ask = price * (1 + half)
                session.add(ExchangeRate(
                    base_currency_id=brl.id,
                    quote_currency_id=quote_ids[code],
                    rate=Decimal(f"{price:.8f}"),
                    bid=Decimal(f"{bid:.8f}"),
                    ask=Decimal(f"{ask:.8f}"),
                    spread=Decimal(f"{spread_pct:.4f}"),
                    rate_type=RateTypeEnum.COMMERCIAL,
                    source_id=source.id,
                    rate_timestamp=ts,
                    collected_at=ts,
                    raw_data='{"source": "seed_demo"}',
                ))
                total += 1
                ts += timedelta(days=1)
    print(f"Inseridas {total} taxas históricas ({DAYS + 1} dias x {len(BASE_RATES)} pares)")

    # Alertas de exemplo
    async with repo.session() as session:
        usd = await repo.get_currency("USD")
        eur = await repo.get_currency("EUR")
        if usd and eur:
            session.add(Alert(
                name="USD acima de 5.60", description="Alerta quando USD/BRL passar de 5.60",
                base_currency_id=brl.id, quote_currency_id=usd.id,
                condition_type="above", threshold_value=Decimal("5.60"),
                priority="high", is_active=True,
            ))
            session.add(Alert(
                name="EUR abaixo de 5.70", description="Alerta quando EUR/BRL cair abaixo de 5.70",
                base_currency_id=brl.id, quote_currency_id=eur.id,
                condition_type="below", threshold_value=Decimal("5.70"),
                priority="medium", is_active=True,
            ))
    print("Alertas demo criados: 2")

    # Modelo de exemplo (será substituído pelos treinados via API)
    async with repo.session() as session:
        usd = await repo.get_currency("USD")
        if usd:
            session.add(ModelRegistry(
                name="USD_linear_trend", version="0.1.0", model_type="linear_trend",
                target_currency_id=usd.id, base_currency_id=brl.id,
                hyperparameters='{"demo": true}',
                status="ready", is_active=True, is_production=True,
                trained_at=datetime.utcnow(),
            ))
    print("Modelo demo criado: 1")

    await repo.close()
    print("Seed concluído!")


if __name__ == "__main__":
    asyncio.run(main())
