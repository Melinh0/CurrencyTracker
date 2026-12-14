
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
import structlog

from currency_tracker.api.schemas import (
    PredictionRequest,
    PredictionResponse,
    TrainingRequest,
    TrainingResponse,
    ModelResponse,
)
from currency_tracker.ml.prediction.service import prediction_service
from currency_tracker.ml.training.pipeline import train_currency_model
from currency_tracker.storage.repository import RateRepository
from currency_tracker.api.dependencies import get_rate_repo

router = APIRouter(prefix="/predictions", tags=["Predictions"])

logger = structlog.get_logger()


@router.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Generate prediction",
    description="Generates future exchange rate predictions using trained ML models"
)
async def generate_prediction(
    request: PredictionRequest,
    repo: RateRepository = Depends(get_rate_repo)
):
    if not prediction_service.repository._session_factory:
        await prediction_service.initialize()

    try:
        result = await prediction_service.predict(
            base=request.base,
            quote=request.quote,
            horizon_days=request.horizon_days,
            model_name=request.model_name,
            confidence_level=request.confidence_level
        )

        if "error" in result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["error"]
            )

        predictions = [
            {
                "day": p["day"],
                "date": p["date"],
                "predicted_rate": p["predicted_rate"],
                "lower_bound": p["lower_bound"],
                "upper_bound": p["upper_bound"],
                "confidence_level": p["confidence_level"]
            }
            for p in result["predictions"]
        ]

        return PredictionResponse(
            base=result["base"],
            quote=result["quote"],
            model=result["model"],
            horizon_days=result["horizon_days"],
            confidence_level=result["confidence_level"],
            predictions=predictions,
            generated_at=result["generated_at"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


@router.post(
    "/predict/batch",
    response_model=dict,
    summary="Generate predictions for multiple currencies",
    description="Generates predictions for multiple currency pairs at once"
)
async def generate_batch_predictions(
    base: str = Query(..., pattern="^[A-Z]{3}$"),
    quotes: List[str] = Query(..., min_length=1),
    horizon_days: int = Query(default=7, ge=1, le=90)
):
    if not prediction_service.repository._session_factory:
        await prediction_service.initialize()

    try:
        results = await prediction_service.predict_multiple(base, quotes, horizon_days)
        return results
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch prediction failed: {str(e)}"
        )


@router.get(
    "/latest/{quote}",
    response_model=PredictionResponse,
    summary="Get latest saved prediction",
    description="Returns the most recent prediction for a currency pair"
)
async def get_latest_prediction(
    quote: str,
    base: str = Query(default="BRL", pattern="^[A-Z]{3}$"),
    model_id: Optional[int] = Query(default=None),
    repo: RateRepository = Depends(get_rate_repo)
):
    if not prediction_service.repository._session_factory:
        await prediction_service.initialize()

    result = await prediction_service.get_latest_prediction(base, quote, model_id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No prediction found for {base}/{quote}"
        )

    predictions = [{
        "day": 1,
        "date": result["prediction_timestamp"][:10],
        "predicted_rate": result["predicted_rate"],
        "lower_bound": result["lower_bound"] or result["predicted_rate"],
        "upper_bound": result["upper_bound"] or result["predicted_rate"],
        "confidence_level": result["confidence_level"] / 100
    }]

    return PredictionResponse(
        base=result["base"],
        quote=result["quote"],
        model=f"model_{result['model_id']}",
        horizon_days=result["horizon_days"],
        confidence_level=result["confidence_level"] / 100,
        predictions=predictions,
        generated_at=result["prediction_timestamp"]
    )



@router.post(
    "/train",
    response_model=TrainingResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Train model",
    description="Trains ML models for a currency pair (runs in background)"
)
async def train_model(
    request: TrainingRequest,
    background_tasks: BackgroundTasks
):
    background_tasks.add_task(
        _train_model_task,
        request.target_currency,
        request.base_currency,
        request.model_types,
        request.prediction_horizon,
        request.lookback_days,
        request.test_size,
        request.min_training_samples
    )

    return TrainingResponse(
        target_currency=request.target_currency,
        base_currency=request.base_currency,
        data_samples=0,
        feature_count=0,
        models_trained=[],
        test_results={},
        timestamp=datetime.utcnow().isoformat()
    )


async def _train_model_task(
    target_currency: str,
    base_currency: str,
    model_types: Optional[List[str]],
    prediction_horizon: int,
    lookback_days: int,
    test_size: float,
    min_training_samples: int
):
    try:
        result = await train_currency_model(
            target_currency=target_currency,
            base_currency=base_currency,
            model_types=model_types,
            prediction_horizon=prediction_horizon,
            lookback_days=lookback_days,
            test_size=test_size,
            min_training_samples=min_training_samples
        )
        print(f"Training completed for {target_currency}: {result}")
    except Exception as e:
        print(f"Training failed for {target_currency}: {e}")


@router.get(
    "/models",
    response_model=List[ModelResponse],
    summary="List trained models",
    description="Returns all trained models for a currency"
)
async def list_models(
    target_currency: str = Query(..., pattern="^[A-Z]{3}$"),
    repo: RateRepository = Depends(get_rate_repo)
):
    models = await repo.get_models_for_currency(target_currency)
    return [ModelResponse.model_validate(m) for m in models]


@router.get(
    "/models/active/{quote}",
    response_model=ModelResponse,
    summary="Get active model",
    description="Returns the currently active production model for a currency pair"
)
async def get_active_model(
    quote: str,
    base: str = Query(default="BRL", pattern="^[A-Z]{3}$"),
    repo: RateRepository = Depends(get_rate_repo)
):
    model = await repo.get_active_model(quote, base)

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active model for {base}/{quote}"
        )

    return ModelResponse.model_validate(model)


from datetime import datetime, timedelta



import numpy as np
from pydantic import BaseModel as _PydanticBaseModel


class FrontendPredictionRequest(_PydanticBaseModel):
    base_currency: str = "BRL"
    quote_currency: str
    horizon_days: int = 7
    model_type: Optional[str] = "auto"


async def _statistical_forecast(
    repo: RateRepository,
    base: str,
    quote: str,
    horizon_days: int,
    model_type: str = "auto",
    confidence_level: float = 0.95,
) -> dict:
    base = base.upper()
    quote = quote.upper()

    end = datetime.utcnow()
    start = end - timedelta(days=365)
    rates = await repo.get_rates_history(base, quote, start, end, limit=100000)

    if not rates or len(rates) < 30:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dados insuficientes para prever {base}/{quote} (mínimo 30 pontos)"
        )

    rates = sorted(rates, key=lambda r: r.rate_timestamp)
    ts = np.array([r.rate_timestamp.timestamp() for r in rates], dtype=float)
    y = np.array([float(r.rate) for r in rates], dtype=float)
    x = (ts - ts[0]) / 86400.0

    coef = np.polyfit(x, y, 1)
    fitted = np.polyval(coef, x)
    resid = y - fitted
    rmse = float(np.sqrt(np.mean(resid ** 2))) or 1e-9

    z = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}.get(round(confidence_level, 2), 1.96)

    last_ts = ts[-1]
    last_x = x[-1]
    n = len(x)

    predictions = []
    for h in range(1, horizon_days + 1):
        xh = last_x + h
        pred = float(np.polyval(coef, xh))
        band = z * rmse * np.sqrt(1.0 + (h / max(n, 1)) * 30.0)
        date = (datetime.utcfromtimestamp(last_ts) + timedelta(days=h)).date().isoformat()
        predictions.append({
            "day": h,
            "date": date,
            "predicted_rate": round(pred, 8),
            "lower_bound": round(max(pred - band, 1e-9), 8),
            "upper_bound": round(pred + band, 8),
            "confidence": confidence_level,
        })

    resolved_model = model_type if model_type and model_type != "auto" else "linear_trend"

    return {
        "base": base,
        "quote": quote,
        "horizon_days": horizon_days,
        "confidence_level": confidence_level,
        "model": {
            "model_type": resolved_model,
            "name": f"{base}{quote}_{resolved_model}",
        },
        "predictions": predictions,
        "generated_at": datetime.utcnow().isoformat(),
    }


@router.get(
    "/{base}/{quote}",
    summary="Get prediction for a pair (path params)",
)
async def get_prediction_by_path(
    base: str,
    quote: str,
    horizon_days: int = Query(default=7, ge=1, le=90),
    model_type: str = Query(default="auto"),
    confidence_level: float = Query(default=0.95, ge=0.5, le=0.99),
    repo: RateRepository = Depends(get_rate_repo)
):
    model_name = None if model_type in (None, "auto", "statistical") else model_type
    try:
        if not prediction_service.repository._session_factory:
            await prediction_service.initialize()
        result = await prediction_service.predict(
            base=base,
            quote=quote,
            horizon_days=horizon_days,
            model_name=model_name,
            confidence_level=confidence_level,
        )
        if "error" not in result and result.get("predictions"):
            return _normalize_model_prediction(result)
    except Exception as e:
        logger.warning("Model prediction failed, using statistical fallback", error=str(e))

    return await _statistical_forecast(
        repo, base, quote, horizon_days, model_type, confidence_level
    )


def _normalize_model_prediction(result: Dict[str, Any]) -> Dict[str, Any]:
    model_label = str(result.get("model") or "ml")
    resolved_type = model_label.split("_", 1)[-1] if "_" in model_label else model_label
    return {
        "base": result["base"],
        "quote": result["quote"],
        "horizon_days": result["horizon_days"],
        "confidence_level": result["confidence_level"],
        "model": {
            "model_type": resolved_type,
            "name": model_label,
        },
        "predictions": result["predictions"],
        "generated_at": result["generated_at"],
    }


@router.post(
    "",
    summary="Generate prediction (frontend body)",
)
@router.post(
    "/",
    include_in_schema=False,
)
async def generate_prediction_frontend(
    request: FrontendPredictionRequest,
    repo: RateRepository = Depends(get_rate_repo)
):
    return await _statistical_forecast(
        repo,
        request.base_currency,
        request.quote_currency,
        request.horizon_days,
        request.model_type or "auto",
    )