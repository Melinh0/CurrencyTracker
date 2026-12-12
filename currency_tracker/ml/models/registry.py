import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import structlog

import joblib
import numpy as np

logger = structlog.get_logger()


@dataclass
class ModelConfig:
    name: str = ""
    model_type: str = "xgboost"
    hyperparameters: Dict[str, Any] = field(default_factory=dict)
    target_currency: str = "USD"
    base_currency: str = "BRL"
    feature_columns: List[str] = field(default_factory=list)
    prediction_horizon: int = 7
    version: str = "0.1.0"
    is_active: bool = True
    is_production: bool = False


def _regression_metrics(y_true, y_pred) -> Dict[str, float]:
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

    y_true = np.asarray(y_true, dtype=float).ravel()
    y_pred = np.asarray(y_pred, dtype=float).ravel()
    mse = float(mean_squared_error(y_true, y_pred))
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
    }


class BaseModel:

    def __init__(self, config: ModelConfig):
        self.config = config
        self.is_trained = False
        self.scaler = None
        self.feature_columns: List[str] = []
        self._estimator: Any = None

    def _build(self):
        raise NotImplementedError

    def _fit(self, X, y, eval_set=None, early_stopping_rounds=None):
        if self._estimator is None:
            self._estimator = self._build()
        fit_kwargs: Dict[str, Any] = {}
        if eval_set is not None and len(eval_set) > 0:
            X_val, y_val = eval_set[0]
            if isinstance(self._estimator, _XGBSklearnLike):
                fit_kwargs["eval_set"] = [(np.asarray(X_val, dtype=float), np.asarray(y_val, dtype=float))]
                fit_kwargs["verbose"] = False
                if early_stopping_rounds:
                    fit_kwargs["early_stopping_rounds"] = early_stopping_rounds
            elif isinstance(self._estimator, _LGBMSklearnLike):
                import lightgbm as lgb

                callbacks = [lgb.early_stopping(early_stopping_rounds or 50, verbose=False), lgb.log_evaluation(0)]
                self._estimator.fit(
                    np.asarray(X, dtype=float), np.asarray(y, dtype=float),
                    eval_set=[(np.asarray(X_val, dtype=float), np.asarray(y_val, dtype=float))],
                    callbacks=callbacks,
                )
                return
        self._estimator.fit(np.asarray(X, dtype=float), np.asarray(y, dtype=float), **fit_kwargs)

    def train(self, X, y, **kwargs) -> Dict[str, Any]:
        eval_set = kwargs.get("eval_set")
        early_stopping_rounds = kwargs.get("early_stopping_rounds")
        self._fit(X, y, eval_set=eval_set, early_stopping_rounds=early_stopping_rounds)
        self.is_trained = True
        return _regression_metrics(y, self._estimator.predict(np.asarray(X, dtype=float)))

    def evaluate(self, X, y) -> Dict[str, Any]:
        if not self.is_trained:
            return {"mae": 0.0, "rmse": 0.0, "r2": 0.0}
        return _regression_metrics(y, self.predict(X))

    def predict(self, X) -> Any:
        if self._estimator is None:
            raise RuntimeError("Model is not trained")
        return self._estimator.predict(np.asarray(X, dtype=float))

    def save(self, path: str) -> None:
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        joblib.dump(self, path)

    def load(self, path: str) -> None:
        loaded = joblib.load(path)
        self.__dict__.update(loaded.__dict__)
        self.is_trained = True


class _XGBSklearnLike:
    pass


class _LGBMSklearnLike:
    pass


class SklearnModel(BaseModel):

    def _build(self):
        from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
        from sklearn.linear_model import ElasticNet, Lasso, Ridge
        from sklearn.neighbors import KNeighborsRegressor
        from sklearn.svm import SVR

        hp = dict(self.config.hyperparameters or {})
        model_type = (self.config.model_type or "ridge").lower()

        if model_type == "random_forest":
            hp.setdefault("n_estimators", 200)
            hp.setdefault("max_depth", 10)
            hp.setdefault("random_state", 42)
            hp.setdefault("n_jobs", -1)
            return RandomForestRegressor(**hp)
        if model_type == "gradient_boosting":
            hp.setdefault("n_estimators", 200)
            hp.setdefault("learning_rate", 0.1)
            hp.setdefault("max_depth", 5)
            hp.setdefault("random_state", 42)
            return GradientBoostingRegressor(**hp)
        if model_type == "svr":
            hp.setdefault("kernel", "rbf")
            return SVR(**hp)
        if model_type == "knn":
            hp.setdefault("n_neighbors", 5)
            return KNeighborsRegressor(**hp)
        if model_type == "lasso":
            return Lasso(**hp)
        if model_type == "elasticnet":
            return ElasticNet(**hp)
        return Ridge(**hp)


class XGBoostModel(BaseModel, _XGBSklearnLike):

    def _build(self):
        import xgboost

        hp = dict(self.config.hyperparameters or {})
        hp.setdefault("n_estimators", 500)
        hp.setdefault("learning_rate", 0.05)
        hp.setdefault("max_depth", 6)
        hp.setdefault("subsample", 0.8)
        hp.setdefault("colsample_bytree", 0.8)
        hp.setdefault("random_state", 42)
        hp.setdefault("n_jobs", -1)
        hp.pop("verbosity", None)
        return xgboost.XGBRegressor(**hp)


class LightGBMModel(BaseModel, _LGBMSklearnLike):

    def _build(self):
        import lightgbm

        hp = dict(self.config.hyperparameters or {})
        hp.setdefault("n_estimators", 500)
        hp.setdefault("learning_rate", 0.05)
        hp.setdefault("max_depth", 6)
        hp.setdefault("subsample", 0.8)
        hp.setdefault("colsample_bytree", 0.8)
        hp.setdefault("random_state", 42)
        hp.setdefault("n_jobs", -1)
        hp.setdefault("verbosity", -1)
        return lightgbm.LGBMRegressor(**hp)


class ARIMAModel(BaseModel):

    def _build(self):
        return None

    def train(self, X, y, **kwargs) -> Dict[str, Any]:
        from statsmodels.tsa.arima.model import ARIMA

        y_arr = np.asarray(y, dtype=float)
        order = (self.config.hyperparameters or {}).get("order", (2, 1, 2))
        self._estimator = ARIMA(y_arr, order=tuple(order)).fit()
        self.is_trained = True
        return _regression_metrics(y_arr, self._estimator.fittedvalues)

    def predict(self, X) -> Any:
        return np.asarray(self._estimator.forecast(steps=np.asarray(X).shape[0]), dtype=float)


class ProphetModel(BaseModel):

    def _build(self):
        return None


class PyTorchLSTMWrapper(BaseModel):

    def _build(self):
        return None


class TensorFlowLSTMWrapper(BaseModel):

    def _build(self):
        return None


class EnsembleModel(BaseModel):

    def __init__(self, config: ModelConfig, models: Optional[List[BaseModel]] = None):
        super().__init__(config)
        self.models = models or []

    def _build(self):
        return None

    def train(self, X, y, **kwargs) -> Dict[str, Any]:
        from sklearn.linear_model import Ridge

        for m in self.models:
            if not m.is_trained:
                m.train(X, y, **kwargs)

        X_arr = np.asarray(X, dtype=float)
        y_arr = np.asarray(y, dtype=float)
        meta = Ridge(alpha=1.0)
        blend = np.column_stack([np.asarray(m.predict(X_arr), dtype=float) for m in self.models])
        meta.fit(blend, y_arr)
        self._estimator = meta
        self.is_trained = True
        return _regression_metrics(y_arr, meta.predict(blend))

    def predict(self, X) -> Any:
        X_arr = np.asarray(X, dtype=float)
        blend = np.column_stack([np.asarray(m.predict(X_arr), dtype=float) for m in self.models])
        return self._estimator.predict(blend)


class ModelFactory:

    _registry: Dict[str, type] = {
        "xgboost": XGBoostModel,
        "lightgbm": LightGBMModel,
        "random_forest": SklearnModel,
        "sklearn": SklearnModel,
        "ridge": SklearnModel,
        "lasso": SklearnModel,
        "elasticnet": SklearnModel,
        "gradient_boosting": SklearnModel,
        "svr": SklearnModel,
        "knn": SklearnModel,
        "arima": ARIMAModel,
        "prophet": ProphetModel,
        "lstm_pytorch": PyTorchLSTMWrapper,
        "lstm_tensorflow": TensorFlowLSTMWrapper,
        "ensemble": EnsembleModel,
    }

    @classmethod
    def create(cls, config: ModelConfig) -> BaseModel:
        model_cls = cls._registry.get(str(config.model_type).lower(), SklearnModel)
        logger.info("creating model", model_type=config.model_type, name=config.name)
        return model_cls(config)

    @classmethod
    def register(cls, model_type: str, model_cls: type) -> None:
        cls._registry[model_type.lower()] = model_cls