
FROM python:3.11-slim as base

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY currency_tracker ./currency_tracker
COPY config ./config
COPY scripts ./scripts

RUN chown -R appuser:appuser /app

FROM base as api

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "currency_tracker.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

FROM base as collector

USER appuser

CMD ["python", "-m", "currency_tracker.collector.scheduler"]

FROM base as ml-trainer

RUN pip install --no-cache-dir optuna shap hyperopt

USER appuser

CMD ["python", "-m", "currency_tracker.ml.training.scheduler"]

FROM base as alerts

USER appuser

CMD ["python", "-m", "currency_tracker.alerts.scheduler"]

FROM base as dashboard

RUN pip install --no-cache-dir streamlit-option-menu streamlit-echarts

USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

CMD ["streamlit", "run", "currency_tracker/dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]

FROM base as dev

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    vim \
    htop \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    pytest pytest-asyncio pytest-cov pytest-mock \
    black ruff mypy pre-commit \
    ipython jupyter

USER appuser

CMD ["sleep", "infinity"]