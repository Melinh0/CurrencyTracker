
import asyncio
import os
from contextlib import asynccontextmanager

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend
import redis.asyncio as redis
import structlog

from backend.api.routes import rates, predictions, currencies, alerts, health, models, assistant, investments, opportunities
from backend.api.dependencies import close_connections
from backend.config.settings import get_settings

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

async def _asset_ticker(interval: int):
    from backend.api.dependencies import get_rate_repo
    from backend.collectors.asset_prices import collect_asset_quotes

    while True:
        try:
            repo = await get_rate_repo()
            await collect_asset_quotes(repo)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.warning("asset ticker failed", error=str(e))
        await asyncio.sleep(interval)

async def _news_crawler(interval: int):
    from backend.api.dependencies import get_rate_repo
    from backend.crawlers.news import crawl_investment_news

    while True:
        try:
            repo = await get_rate_repo()
            await crawl_investment_news(repo)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.warning("news crawler failed", error=str(e))
        await asyncio.sleep(interval)

async def _demo_ticker(interval: int, base: str):
    from backend.api.dependencies import get_rate_repo

    while True:
        try:
            await asyncio.sleep(interval)
            repo = await get_rate_repo()
            n = await repo.append_demo_tick(base)
            if n:
                logger.info("demo tick", base=base, pairs=n, interval=interval)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.warning("demo tick failed", error=str(e))

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    logger.info("Starting CurrencyTracker API", version="0.1.0")

    try:
        redis_client = redis.from_url(settings.redis.url, encoding="utf-8", decode_responses=True)
        FastAPICache.init(RedisBackend(redis_client), prefix="currency-tracker-cache")
        logger.info("Redis cache initialized")
    except Exception as e:
        logger.warning("Redis cache not available", error=str(e))

    demo_interval = int(os.getenv("DEMO_TICK_INTERVAL_SECONDS", "30"))
    demo_task = None
    if demo_interval > 0:
        demo_task = asyncio.create_task(_demo_ticker(demo_interval, settings.base_currency))
        logger.info("Demo ticker started", base=settings.base_currency, interval=demo_interval)

    asset_interval = int(os.getenv("ASSET_TICK_INTERVAL_SECONDS", "900"))
    asset_task = None
    if asset_interval > 0:
        asset_task = asyncio.create_task(_asset_ticker(asset_interval))
        logger.info("Asset ticker started", interval=asset_interval)

    crawl_interval = int(os.getenv("CRAWL_INTERVAL_SECONDS", "1800"))
    crawl_task = None
    if crawl_interval > 0:
        crawl_task = asyncio.create_task(_news_crawler(crawl_interval))
        logger.info("News crawler started", interval=crawl_interval)

    yield

    for task in (demo_task, asset_task, crawl_task):
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    logger.info("Shutting down CurrencyTracker API")
    await close_connections()

def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="CurrencyTracker API",
        description="Real-time exchange rate monitoring and prediction API",
        version="0.1.0",
        docs_url="/docs" if settings.features.enable_api_docs else None,
        redoc_url="/redoc" if settings.features.enable_api_docs else None,
        openapi_url="/openapi.json" if settings.features.enable_api_docs else None,
        lifespan=lifespan
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    api_prefix = settings.api_v1_prefix

    app.include_router(health.router, prefix=api_prefix)
    app.include_router(rates.router, prefix=api_prefix)
    app.include_router(predictions.router, prefix=api_prefix)
    app.include_router(currencies.router, prefix=api_prefix)
    app.include_router(alerts.router, prefix=api_prefix)
    app.include_router(models.router, prefix=api_prefix)
    app.include_router(assistant.router, prefix=api_prefix)
    app.include_router(investments.router, prefix=api_prefix)
    app.include_router(opportunities.router, prefix=api_prefix)

    @app.get("/")
    async def root():
        return {
            "name": "CurrencyTracker API",
            "version": "0.1.0",
            "description": "Real-time exchange rate monitoring and prediction",
            "docs": f"{api_prefix}/docs" if settings.features.enable_api_docs else "disabled"
        }

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_config=None
    )