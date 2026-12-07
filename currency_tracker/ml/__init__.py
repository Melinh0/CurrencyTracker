from .features.engineering import FeatureEngineer, FeatureConfig, FeatureType, create_lagged_dataset, add_external_features

# Models registry pode não existir em todas as instalações
try:
    from .models.registry import ModelFactory, ModelConfig, BaseModel, SklearnModel, XGBoostModel, LightGBMModel, ARIMAModel, ProphetModel, PyTorchLSTMWrapper, TensorFlowLSTMWrapper, EnsembleModel
except ImportError:
    ModelFactory = None
    ModelConfig = None
    BaseModel = None
    SklearnModel = None
    XGBoostModel = None
    LightGBMModel = None
    ARIMAModel = None
    ProphetModel = None
    PyTorchLSTMWrapper = None
    TensorFlowLSTMWrapper = None
    EnsembleModel = None

try:
    from .training.pipeline import TrainingPipeline, TrainingConfig, train_currency_model
except ImportError:
    TrainingPipeline = None
    TrainingConfig = None
    train_currency_model = None

try:
    from .training.scheduler import MLTrainingScheduler
except ImportError:
    MLTrainingScheduler = None

try:
    from .prediction.service import PredictionService, prediction_service
except ImportError:
    PredictionService = None
    prediction_service = None

__all__ = ['FeatureEngineer', 'FeatureConfig', 'FeatureType', 'create_lagged_dataset', 'add_external_features', 'ModelFactory', 'ModelConfig', 'BaseModel', 'SklearnModel', 'XGBoostModel', 'LightGBMModel', 'ARIMAModel', 'ProphetModel', 'PyTorchLSTMWrapper', 'TensorFlowLSTMWrapper', 'EnsembleModel', 'TrainingPipeline', 'TrainingConfig', 'train_currency_model', 'MLTrainingScheduler', 'PredictionService', 'prediction_service']
