# ============================================
# CurrencyTracker - Health Check Routes
# ============================================

from fastapi import APIRouter, Depends
from datetime import datetime
from sqlalchemy import text

from currency_tracker.api.schemas import HealthResponse
from currency_tracker.storage.repository import RateRepository
from currency_tracker.storage.influxdb_client import InfluxDBClient
from currency_tracker.api.dependencies import get_rate_repo, get_influxdb
from currency_tracker.config.settings import get_settings

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "/",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns the health status of all services"
)
async def health_check(
    repo: RateRepository = Depends(get_rate_repo),
    influxdb: InfluxDBClient = Depends(get_influxdb)
):
    """Verifica saúde de todos os serviços"""
    settings = get_settings()

    services = {}

    # Database (PostgreSQL/SQLite)
    try:
        async with repo.session() as session:
            await session.execute(text("SELECT 1"))
        services["database"] = True
    except Exception:
        services["database"] = False

    # InfluxDB (opcional)
    try:
        services["influxdb"] = bool(await influxdb.health_check())
    except Exception:
        services["influxdb"] = False

    # Redis (opcional)
    services["redis"] = False

    # MLflow (opcional)
    services["mlflow"] = False

    # Overall status
    all_healthy = all(services.values())
    status = "healthy" if all_healthy else "degraded"

    return HealthResponse(
        status=status,
        timestamp=datetime.utcnow(),
        version="0.1.0",
        services=services
    )


@router.get(
    "/live",
    summary="Liveness probe",
    description="Kubernetes liveness probe endpoint"
)
async def liveness():
    """Liveness probe - sempre retorna 200 se a app está rodando"""
    return {"status": "alive"}


@router.get(
    "/ready",
    summary="Readiness probe",
    description="Kubernetes readiness probe endpoint"
)
async def readiness(
    repo: RateRepository = Depends(get_rate_repo),
    influxdb: InfluxDBClient = Depends(get_influxdb)
):
    """Readiness probe - verifica se app pode servir tráfego"""
    services = {}

    # Database
    try:
        async with repo.session() as session:
            await session.execute(text("SELECT 1"))
        services["database"] = True
    except Exception:
        services["database"] = False

    # InfluxDB (opcional - não bloqueia readiness)
    try:
        services["influxdb"] = bool(await influxdb.health_check())
    except Exception:
        services["influxdb"] = False

    all_ready = bool(services.get("database"))

    if not all_ready:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=503,
            detail={"status": "not ready", "services": services}
        )

    return {"status": "ready", "services": services}