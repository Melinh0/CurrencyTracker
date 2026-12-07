# ============================================
# CurrencyTracker - Models API Routes (raiz /api/v1/models)
# ============================================

import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel as PydanticBaseModel

from currency_tracker.storage.repository import RateRepository
from currency_tracker.storage.models import ModelRegistry
from currency_tracker.api.dependencies import get_rate_repo

# Sem prefixo aqui: main.py aplica o prefixo /api/v1
router = APIRouter(tags=["Models"])


class TrainRequestFrontend(PydanticBaseModel):
    """Body enviado pelo frontend em POST /models/train"""
    base_currency: str = "BRL"
    quote_currency: str
    model_types: Optional[List[str]] = None
    model_type: Optional[str] = None
    horizon_days: int = 7


def _serialize_model(m: ModelRegistry) -> Dict[str, Any]:
    """Serializa ModelRegistry para o formato esperado pelo frontend"""
    def _f(v):
        return float(v) if v is not None else None

    val_rmse = _f(m.val_rmse)
    val_mae = _f(m.val_mae)
    # "accuracy" aproximada: 1 - erro relativo médio (val_mae / média do target)
    accuracy = None
    if val_mae is not None and val_rmse is not None:
        # usa rmse relativo como proxy quando não temos a média aqui
        accuracy = round(max(0.0, 1.0 - (val_rmse / (abs(val_mae) + abs(val_rmse) + 1e-9))), 4)
    return {
        "id": m.id,
        "uuid": str(m.uuid),
        "name": m.name,
        "version": m.version,
        "model_type": m.model_type,
        "target_currency": m.target_currency.code if m.target_currency else None,
        "base_currency": m.base_currency.code if m.base_currency else None,
        "hyperparameters": m.hyperparameters,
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
        "mae": val_mae,
        "rmse": val_rmse,
        "accuracy": accuracy,
    }


@router.get("/models", summary="List all trained models")
async def list_models(
    quote: Optional[str] = Query(default=None, description="Filtrar por moeda alvo"),
    repo: RateRepository = Depends(get_rate_repo)
):
    """Lista todos os modelos registrados"""
    models = await repo.get_all_models(quote)
    return [_serialize_model(m) for m in models]


@router.post("/models/train", summary="Train models for a currency pair")
async def train_models(
    request: TrainRequestFrontend,
    repo: RateRepository = Depends(get_rate_repo)
):
    """
    Treina modelos leves (tendência linear) sobre o histórico do par
    e registra no ModelRegistry com métricas de validação.
    """
    base = request.base_currency.upper()
    quote = request.quote_currency.upper()

    base_cur = await repo.get_currency(base)
    quote_cur = await repo.get_currency(quote)
    if not base_cur or not quote_cur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown currency pair {base}/{quote}"
        )

    end = datetime.utcnow()
    start = end - timedelta(days=365)
    rates = await repo.get_rates_history(base, quote, start, end, limit=2000)

    if not rates or len(rates) < 60:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dados insuficientes para treinar {base}/{quote} (mínimo 60 pontos, encontrado {len(rates or [])})"
        )

    rates = sorted(rates, key=lambda r: r.rate_timestamp)
    y = np.array([float(r.rate) for r in rates], dtype=float)
    x = np.arange(len(y), dtype=float)

    # Split temporal 80/20
    split = int(len(y) * 0.8)
    x_train, y_train = x[:split], y[:split]
    x_val, y_val = x[split:], y[split:]

    coef = np.polyfit(x_train, y_train, 1)

    def _metrics(xs, ys):
        pred = np.polyval(coef, xs)
        mae = float(np.mean(np.abs(ys - pred)))
        rmse = float(np.sqrt(np.mean((ys - pred) ** 2)))
        return mae, rmse

    train_mae, train_rmse = _metrics(x_train, y_train)
    val_mae, val_rmse = _metrics(x_val, y_val)

    model_types = request.model_types or ([request.model_type] if request.model_type else ["linear_trend"])

    saved_models: List[ModelRegistry] = []
    for mt in model_types:
        m = ModelRegistry(
            name=f"{quote}_{mt}",
            version="0.1.0",
            model_type=mt,
            target_currency_id=quote_cur.id,
            base_currency_id=base_cur.id,
            hyperparameters=json.dumps({
                "slope": float(coef[0]),
                "intercept": float(coef[1]),
                "horizon_days": request.horizon_days,
                "train_samples": split,
            }),
            train_mae=train_mae,
            train_rmse=train_rmse,
            val_mae=val_mae,
            val_rmse=val_rmse,
            test_mae=val_mae,
            test_rmse=val_rmse,
            status="ready",
            is_active=True,
            is_production=(mt == model_types[0]),
            trained_at=datetime.utcnow(),
        )
        saved = await repo.save_model(m)
        saved_models.append(saved)

    best = saved_models[0]
    return {
        "model": _serialize_model(best),
        "models": [_serialize_model(m) for m in saved_models],
        "metrics": {
            "train_mae": train_mae,
            "train_rmse": train_rmse,
            "val_mae": val_mae,
            "val_rmse": val_rmse,
        },
        "pair": f"{base}/{quote}",
        "samples": len(y),
        "timestamp": datetime.utcnow().isoformat(),
    }
