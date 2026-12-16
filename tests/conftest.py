import asyncio
import math
import os
import tempfile
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

_TMP_DB = os.path.join(tempfile.mkdtemp(prefix="ct-tests-"), "test.db")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TMP_DB}"
os.environ["DEMO_TICK_INTERVAL_SECONDS"] = "0"
os.environ["ASSET_TICK_INTERVAL_SECONDS"] = "0"
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"


def _seed():
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from backend.config.settings import get_settings
    from backend.storage.models import (
        Base, Currency, DataSource, ExchangeRate,
    )

    async def run():
        settings = get_settings()
        engine = create_async_engine(settings.database.url)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        Session = async_sessionmaker(engine, expire_on_commit=False)
        async with Session() as session:
            session.add(Currency(code="BRL", name="Real Brasileiro", symbol="R$", is_base=True, is_active=True))
            session.add(Currency(code="USD", name="Dolar Americano", symbol="$", is_active=True))
            session.add(Currency(code="EUR", name="Euro", symbol="E", is_active=True))
            session.add(DataSource(name="awesomeapi", display_name="AwesomeAPI", is_active=True))
            await session.commit()

            result = await session.execute(select(Currency))
            ids = {c.code: c.id for c in result.scalars()}
            src = (await session.execute(select(DataSource))).scalars().first()

            now = datetime.utcnow()
            for quote, base_rate in {"USD": 5.20, "EUR": 5.70}.items():
                for day in range(90, -1, -1):
                    ts = now.replace(hour=12, minute=0, second=0, microsecond=0) - timedelta(days=day)
                    mid = base_rate * (1 + 0.02 * math.sin((90 - day) / 9.0) + (90 - day) * 0.0004)
                    session.add(ExchangeRate(
                        base_currency_id=ids["BRL"],
                        quote_currency_id=ids[quote],
                        rate=Decimal(str(round(mid, 6))),
                        bid=Decimal(str(round(mid - 0.01, 6))),
                        ask=Decimal(str(round(mid + 0.01, 6))),
                        source_id=src.id,
                        rate_timestamp=ts,
                        collected_at=ts,
                    ))
            await session.commit()
        await engine.dispose()

    asyncio.run(run())


@pytest.fixture(scope="session")
def client():
    _seed()
    from fastapi.testclient import TestClient
    from backend.api.main import app

    with TestClient(app) as c:
        yield c
