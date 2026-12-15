
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel as PydanticBaseModel
import structlog
import json

from backend.ml.training.pipeline import train_currency_model
from backend.storage.repository import RateRepository
from backend.api.dependencies import get_rate_repo

router = APIRouter(tags=["Models"])

logger = structlog.get_logger()


class TrainRequestFrontend(PydanticBaseModel):
    base_currency: str = "BRL"
    quote_currency: str
    model_types: Optional[List[str]] = None
    model_type: Optional[str] = None
    horizon_days: int = 7
    lookback_days: int = 1095


def _serialize_model(m) -> Dict[str, Any]:
    def _f(v):
        return float(v) if v is not None else None

    hyperparameters = m.hyperparameters
    if isinstance(hyperparameters, str):
        try:
            hyperparameters = json.loads(hyperparameters)
        except Exception:
            hyperparameters = {}

    val_rmse = _f(m.val_rmse)
    val_mae = _f(m.val_mae)
    accuracy = None
    if val_mae is not None and val_rmse is not None:
        accuracy = round(max(0.0, 1.0 - (val_rmse / (abs(val_mae) + abs(val_rmse) + 1e-9))), 4)
    return {
        "id": m.id,
        "uuid": str(m.uuid),
        "name": m.name,
        "version": m.version,
        "model_type": m.model_type,
        "target_currency": m.target_currency.code if m.target_currency else None,
        "base_currency": m.base_currency.code if m.base_currency else None,
        "hyperparameters": hyperparameters,
        "trained_at": m.trained_at.isoformat() if m.trained_at else None,
        "is_active": m.is_active,
        "is_production": m.is_production,
        "status": m.status,
        "train_mae": _f(m.train_mae),
        "train_rmse": _f(m.train_rmse),
        "val_mae": _f(m.val_mae),
        "val_rmse": val_rmse,
        "test_mae": _f(m.test_mae),
        "test_rmse": _f(m.test_rmse),
        "model_path": m.model_path,
        "mae": val_mae,
        "rmse": val_rmse,
        "accuracy": accuracy,
    }


@router.get("/models", summary="List all trained models")
async def list_models(
    quote: Optional[str] = Query(default=None, description="Filtrar por moeda alvo"),
    repo: RateRepository = Depends(get_rate_repo)
):
    models = await repo.get_all_models(quote)
    return [_serialize_model(m) for m in models]


@router.post("/models/train", summary="Train models for a currency pair")
async def train_models(
    request: TrainRequestFrontend,
    repo: RateRepository = Depends(get_rate_repo)
):
    base = request.base_currency.upper()
    quote = request.quote_currency.upper()

    base_cur = await repo.get_currency(base)
    quote_cur = await repo.get_currency(quote)
    if not base_cur or not quote_cur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown currency pair {base}/{quote}"
        )

    model_types = request.model_types or ([request.model_type] if request.model_type else ["linear_trend"])

    try:
        result = await train_currency_model(
            target_currency=quote,
            base_currency=base,
            model_types=model_types,
            prediction_horizon=request.horizon_days,
            lookback_days=min(max(request.lookback_days, 30), 3650),
            test_size=0.2,
            min_training_samples=60,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.exception("Training failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Falha ao treinar modelos: {str(e)}",
        )

    registered = await repo.get_all_models(quote)
    registered = [m for m in registered if m.base_currency and m.base_currency.code == base]
    registered = sorted(registered, key=lambda m: m.trained_at or datetime.min, reverse=True)

    if not registered:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Nenhum modelo foi registrado",
        )

    metrics = {
        "train_mae": None,
        "train_rmse": None,
        "val_mae": None,
        "val_rmse": None,
    }
    for mt, res in (result.get("test_results") or {}).items():
        metrics.setdefault(mt, res)

    return {
        "model": _serialize_model(registered[0]),
        "models": [_serialize_model(m) for m in registered],
        "metrics": metrics,
        "pair": f"{base}/{quote}",
        "samples": result.get("data_samples", 0),
        "feature_count": result.get("feature_count", 0),
        "timestamp": result.get("timestamp") or datetime.utcnow().isoformat(),
    }
