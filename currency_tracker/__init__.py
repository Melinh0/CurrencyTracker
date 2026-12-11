
__version__ = "0.1.0"
__author__ = "CurrencyTracker Team"
__description__ = "Real-time exchange rate monitoring and prediction system"

from .config import settings, get_settings, get_currency_config

try:
    from .collector import CollectorScheduler, source_factory
except ImportError:
    CollectorScheduler = None
    source_factory = None

try:
    from .storage import RateRepository, InfluxDBClient
except ImportError:
    RateRepository = None
    InfluxDBClient = None

try:
    from .ml import (
        TrainingPipeline,
        PredictionService,
        ModelFactory,
        FeatureEngineer
    )
except ImportError:
    TrainingPipeline = None
    PredictionService = None
    ModelFactory = None
    FeatureEngineer = None

try:
    from .api import create_app, app
except ImportError:
    create_app = None
    app = None

try:
    from .alerts import AlertsScheduler
except ImportError:
    AlertsScheduler = None

__all__ = [
    "__version__",
    "__author__",
    "__description__",
    "settings",
    "get_settings",
    "get_currency_config",
    "CollectorScheduler",
    "source_factory",
    "RateRepository",
    "InfluxDBClient",
    "TrainingPipeline",
    "PredictionService",
    "ModelFactory",
    "FeatureEngineer",
    "create_app",
    "app",
    "AlertsScheduler",
]
