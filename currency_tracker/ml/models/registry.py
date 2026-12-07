# ============================================
# CurrencyTracker - Model Registry (stub)
# ============================================
# Implementação mínima para permitir importação do pacote.
# Substitua por implementações reais de ML quando disponíveis.

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import structlog

logger = structlog.get_logger()


@dataclass
class ModelConfig:
    """Configuração de um modelo de ML"""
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


class BaseModel:
    """Classe base para modelos de ML"""

    def __init__(self, config: ModelConfig):
        self.config = config
        self.is_trained = False

    def train(self, X, y, **kwargs) -> Dict[str, Any]:
        self.is_trained = True
        return {"mae": 0.0, "rmse": 0.0, "r2": 0.0}

    def predict(self, X) -> Any:
        raise NotImplementedError

    def save(self, path: str) -> None:
        logger.info("model.save stub", path=path, model=self.config.name)

    def load(self, path: str) -> None:
        self.is_trained = True
        logger.info("model.load stub", path=path, model=self.config.name)


class SklearnModel(BaseModel):
    pass


class XGBoostModel(BaseModel):
    pass


class LightGBMModel(BaseModel):
    pass


class ARIMAModel(BaseModel):
    pass


class ProphetModel(BaseModel):
    pass


class PyTorchLSTMWrapper(BaseModel):
    pass


class TensorFlowLSTMWrapper(BaseModel):
    pass


class EnsembleModel(BaseModel):
    def __init__(self, config: ModelConfig, models: Optional[List[BaseModel]] = None):
        super().__init__(config)
        self.models = models or []


class ModelFactory:
    """Fábrica de modelos"""

    _registry: Dict[str, type] = {
        "xgboost": XGBoostModel,
        "lightgbm": LightGBMModel,
        "random_forest": SklearnModel,
        "sklearn": SklearnModel,
        "arima": ARIMAModel,
        "prophet": ProphetModel,
        "lstm_pytorch": PyTorchLSTMWrapper,
        "lstm_tensorflow": TensorFlowLSTMWrapper,
        "ensemble": EnsembleModel,
    }

    @classmethod
    def create(cls, config: ModelConfig) -> BaseModel:
        model_cls = cls._registry.get(config.model_type.lower(), SklearnModel)
        logger.info("creating model", model_type=config.model_type, name=config.name)
        return model_cls(config)

    @classmethod
    def register(cls, model_type: str, model_cls: type) -> None:
        cls._registry[model_type.lower()] = model_cls
