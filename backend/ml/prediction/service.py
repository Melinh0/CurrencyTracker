
import math
from datetime import datetime, timedelta
from decimal import Decimal
from statistics import NormalDist
from typing import List, Dict, Any, Optional, Tuple
import structlog
import pandas as pd

from backend.ml.models.registry import ModelFactory, ModelConfig, BaseModel
from backend.ml.features.engineering import FeatureEngineer, FeatureConfig, create_lagged_dataset
from backend.storage.repository import RateRepository
from backend.storage.models import Prediction
from backend.storage.influxdb_client import InfluxDBClient
from backend.config.settings import get_settings

logger = structlog.get_logger()


def z_score_for(confidence_level: float) -> float:
    cl = min(max(float(confidence_level), 0.5), 0.999)
    return NormalDist().inv_cdf(0.5 + cl / 2.0)


def daily_volatility(df: Optional[pd.DataFrame]) -> float:
    if df is None or len(df) <= 5 or "rate" not in df.columns:
        return 0.006
    try:
        rets = df["rate"].pct_change().dropna()
        vol = float(rets.std())
        if not math.isfinite(vol) or vol <= 0:
            return 0.006
        return max(vol, 0.002)
    except Exception:
        return 0.006


def compute_interval(
    predicted_rate: float,
    vol: float,
    day: int,
    confidence_level: float,
) -> Tuple[float, float]:
    z = z_score_for(confidence_level)
    margin = abs(predicted_rate) * max(vol, 0.002) * math.sqrt(max(day, 1)) * z
    return predicted_rate - margin, predicted_rate + margin


class PredictionService:

    def __init__(self):
        self.settings = get_settings()
        self.repository = RateRepository()
        self.influxdb = InfluxDBClient()
        self.feature_engineer = FeatureEngineer(FeatureConfig())
        self._model_cache: Dict[str, BaseModel] = {}
        self._cache_timestamps: Dict[str, datetime] = {}
        self._cache_ttl = timedelta(hours=1)

    async def initialize(self):
        await self.repository.initialize()
        try:
            await self.influxdb.connect()
        except Exception as e:
            logger.warning("InfluxDB unavailable, predictions will not be mirrored", error=str(e))

    async def close(self):
        await self.repository.close()
        await self.influxdb.close()
        self._model_cache.clear()

    async def predict(
        self,
        base: str,
        quote: str,
        horizon_days: int = 7,
        model_name: Optional[str] = None,
        confidence_level: float = 0.95
    ) -> Dict[str, Any]:
        model = await self._load_model(base, quote, model_name)
        if not model:
            return {"error": "No trained model available", "base": base, "quote": quote}

        lookback_days = max(240, horizon_days * 4)
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=lookback_days)

        rates = await self.repository.get_rates_history(
            base=base,
            quote=quote,
            start_date=start_date,
            end_date=end_date,
            limit=100000
        )

        if len(rates) < 30:
            return {"error": "Insufficient historical data", "base": base, "quote": quote}

        df = self._rates_to_dataframe(rates)
        features_df = self._prepare_features(df, base, quote)

        predictions = await self._generate_predictions(
            model, features_df, horizon_days, confidence_level, df=df
        )

        await self._save_predictions(base, quote, model, predictions)

        return {
            "base": base,
            "quote": quote,
            "model": model.config.name if hasattr(model, 'config') else "unknown",
            "horizon_days": horizon_days,
            "confidence_level": confidence_level,
            "predictions": predictions,
            "generated_at": datetime.utcnow().isoformat()
        }

    async def predict_multiple(
        self,
        base: str,
        quotes: List[str],
        horizon_days: int = 7
    ) -> Dict[str, Dict]:
        results = {}
        for quote in quotes:
            try:
                results[quote] = await self.predict(base, quote, horizon_days)
            except Exception as e:
                logger.error("Prediction failed", base=base, quote=quote, error=str(e))
                results[quote] = {"error": str(e), "base": base, "quote": quote}
        return results

    async def get_latest_prediction(
        self,
        base: str,
        quote: str,
        model_id: Optional[int] = None
    ) -> Optional[Dict]:
        preds = await self.repository.get_predictions(base, quote, model_id, limit=1)
        if preds:
            p = preds[0]
            return {
                "base": base,
                "quote": quote,
                "predicted_rate": float(p.predicted_rate),
                "lower_bound": float(p.lower_bound) if p.lower_bound else None,
                "upper_bound": float(p.upper_bound) if p.upper_bound else None,
                "confidence_level": float(p.confidence_level),
                "prediction_timestamp": p.prediction_timestamp.isoformat(),
                "horizon_days": p.horizon_days,
                "model_id": p.model_id
            }
        return None

    async def _load_model(
        self,
        base: str,
        quote: str,
        model_name: Optional[str]
    ) -> Optional[BaseModel]:
        cache_key = f"{base}_{quote}_{model_name or 'best'}"

        if cache_key in self._model_cache:
            cached_time = self._cache_timestamps.get(cache_key)
            if cached_time and datetime.utcnow() - cached_time < self._cache_ttl:
                return self._model_cache[cache_key]

        if model_name:
            models = await self.repository.get_models_for_currency(quote)
            model_registry = next(
                (m for m in models if m.name == model_name or m.model_type == model_name.lower()),
                None,
            )
        else:
            model_registry = await self.repository.get_active_model(quote, base)
            if model_registry and not model_registry.model_path:
                candidates = await self.repository.get_models_for_currency(quote)
                model_registry = next(
                    (
                        m for m in candidates
                        if m.model_path and (m.base_currency is None or m.base_currency.code == base.upper())
                    ),
                    None,
                )

        if not model_registry or not model_registry.model_path:
            return None

        hyperparameters = model_registry.hyperparameters
        if isinstance(hyperparameters, str):
            import json
            try:
                hyperparameters = json.loads(hyperparameters)
            except Exception:
                hyperparameters = {}
        hyperparameters = hyperparameters or {}

        config = ModelConfig(
            name=model_registry.name,
            model_type=model_registry.model_type,
            hyperparameters=hyperparameters,
            target_currency=quote,
            base_currency=base,
            prediction_horizon=hyperparameters.get("prediction_horizon", 1)
        )

        model = ModelFactory.create(config)
        try:
            model.load(f"{model_registry.model_path}/model.pkl")
        except Exception as e:
            logger.warning("Model file could not be loaded", path=model_registry.model_path, error=str(e))
            return None

        import joblib
        scaler_path = f"{model_registry.model_path}/scaler.pkl"
        try:
            model.scaler = joblib.load(scaler_path)
            self.feature_engineer.scaler = model.scaler
            self.feature_engineer._fitted = True
        except Exception:
            pass

        self._model_cache[cache_key] = model
        self._cache_timestamps[cache_key] = datetime.utcnow()

        return model

    def _rates_to_dataframe(self, rates: List) -> pd.DataFrame:
        data = []
        for r in rates:
            data.append({
                "timestamp": r.rate_timestamp,
                "rate": float(r.rate),
                "bid": float(r.bid) if r.bid else None,
                "ask": float(r.ask) if r.ask else None
            })
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.sort_values("timestamp").reset_index(drop=True)
        df = df.drop_duplicates(subset=["timestamp"], keep="last")
        df["_day"] = df["timestamp"].dt.floor("D")
        daily = df.groupby("_day").agg(
            rate=("rate", "last"),
            bid=("bid", "last"),
            ask=("ask", "last"),
        ).reset_index().rename(columns={"_day": "timestamp"})
        return daily.sort_values("timestamp").reset_index(drop=True)

    def _prepare_features(self, df: pd.DataFrame, base: str, quote: str) -> pd.DataFrame:
        df_lagged = create_lagged_dataset(df, "rate", n_lags=30, horizon=1)

        features_df = self.feature_engineer.create_features(
            df_lagged, target_col="rate", date_col="timestamp"
        )

        features_df = features_df.drop(columns=["target", "target_return"], errors="ignore")

        features_df = features_df.dropna()

        return features_df

    async def _generate_predictions(
        self,
        model: BaseModel,
        features_df: pd.DataFrame,
        horizon_days: int,
        confidence_level: float,
        df: Optional[pd.DataFrame] = None,
    ) -> List[Dict]:
        predictions = []

        work_df = df.copy() if df is not None else None
        vol = daily_volatility(df)

        for day in range(1, horizon_days + 1):
            if work_df is not None:
                step_features = self._prepare_features(work_df, "", "")
                X_current = self.feature_engineer.transform(step_features.iloc[-1:])
            else:
                X_current = self.feature_engineer.transform(features_df.iloc[-1:])

            pred = model.predict(X_current)
            predicted_rate = float(pred[0]) if len(pred) > 0 else float(pred)

            lower_bound, upper_bound = compute_interval(predicted_rate, vol, day, confidence_level)

            prediction_timestamp = datetime.utcnow() + timedelta(days=day)

            predictions.append({
                "day": day,
                "date": prediction_timestamp.date().isoformat(),
                "predicted_rate": predicted_rate,
                "lower_bound": lower_bound,
                "upper_bound": upper_bound,
                "confidence_level": confidence_level
            })

            if work_df is not None:
                new_row = pd.DataFrame({
                    "timestamp": [prediction_timestamp],
                    "rate": [predicted_rate],
                    "bid": [None],
                    "ask": [None],
                })
                work_df = pd.concat([work_df, new_row], ignore_index=True)

        return predictions

    async def _save_predictions(
        self,
        base: str,
        quote: str,
        model: BaseModel,
        predictions: List[Dict]
    ):
        models = await self.repository.get_models_for_currency(quote)
        model_name = getattr(model, "config", None)
        model_name = model_name.name if model_name is not None else ""
        model_registry = next((m for m in models if m.name == model_name), None)

        if not model_registry:
            return

        base_cur = await self.repository.get_currency(base)
        quote_cur = await self.repository.get_currency(quote)
        base_id = base_cur.id if base_cur else 0
        quote_id = quote_cur.id if quote_cur else 0

        for pred in predictions:
            prediction = Prediction(
                model_id=model_registry.id,
                base_currency_id=base_id,
                quote_currency_id=quote_id,
                prediction_timestamp=datetime.fromisoformat(pred["date"]),
                predicted_rate=Decimal(str(pred["predicted_rate"])),
                lower_bound=Decimal(str(pred["lower_bound"])) if pred["lower_bound"] else None,
                upper_bound=Decimal(str(pred["upper_bound"])) if pred["upper_bound"] else None,
                confidence_level=Decimal(str(pred["confidence_level"] * 100)),
                horizon_days=pred["day"]
            )
            await self.repository.save_prediction(prediction)

            try:
                await self.influxdb.write_prediction(
                    base=base,
                    quote=quote,
                    model_name=model_registry.name,
                    prediction_timestamp=datetime.fromisoformat(pred["date"]),
                    predicted_rate=pred["predicted_rate"],
                    lower_bound=pred["lower_bound"],
                    upper_bound=pred["upper_bound"],
                    confidence_level=pred["confidence_level"] * 100,
                    horizon_days=pred["day"]
                )
            except Exception as e:
                logger.warning("InfluxDB mirror skipped", error=str(e))


prediction_service = PredictionService()