# ============================================
# CurrencyTracker - Alerts API Routes
# ============================================

from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from currency_tracker.api.schemas import AlertBase, AlertResponse
from currency_tracker.storage.repository import RateRepository
from currency_tracker.storage.models import Alert
from currency_tracker.api.dependencies import get_rate_repo

router = APIRouter(prefix="/alerts", tags=["Alerts"])


def _serialize_alert(a: Alert) -> Dict[str, Any]:
    """Serializa Alert para o formato esperado pelo frontend"""
    return {
        "id": a.id,
        "uuid": str(a.uuid),
        "name": a.name,
        "description": a.description,
        "base_currency": a.base_currency.code if a.base_currency else None,
        "quote_currency": a.quote_currency.code if a.quote_currency else None,
        "condition_type": a.condition_type,
        "threshold_value": float(a.threshold_value),
        "check_interval_seconds": a.check_interval_seconds,
        "cooldown_seconds": a.cooldown_seconds,
        "is_active": a.is_active,
        "last_triggered": a.last_triggered.isoformat() if a.last_triggered else None,
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
        "priority": a.priority,
        "notify_telegram": a.notify_telegram,
        "notify_discord": a.notify_discord,
        "notify_email": a.notify_email,
        "notify_webhook": a.notify_webhook,
        "webhook_url": a.webhook_url,
    }


@router.post(
    "",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
    summary="Create alert",
    description="Creates a new price alert for a currency pair"
)
@router.post(
    "/",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
async def create_alert(
    alert: AlertBase,
    repo: RateRepository = Depends(get_rate_repo)
):
    """Cria novo alerta"""
    base_cur = await repo.get_currency(alert.base_currency)
    quote_cur = await repo.get_currency(alert.quote_currency)

    if not base_cur or not quote_cur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid currency codes"
        )

    db_alert = Alert(
        name=alert.name,
        description=alert.description,
        base_currency_id=base_cur.id,
        quote_currency_id=quote_cur.id,
        condition_type=alert.condition_type,
        threshold_value=alert.threshold_value,
        check_interval_seconds=alert.check_interval_seconds,
        cooldown_seconds=alert.cooldown_seconds,
        priority=alert.priority,
        notify_telegram=alert.notify_telegram,
        notify_discord=alert.notify_discord,
        notify_email=alert.notify_email,
        notify_webhook=alert.notify_webhook,
        webhook_url=alert.webhook_url,
        is_active=True
    )

    saved = await repo.save_alert(db_alert)
    # Recarrega com relacionamentos para serializar
    saved = await repo.get_alert(saved.id)
    return _serialize_alert(saved)


@router.get(
    "",
    summary="List alerts",
    description="Returns all configured alerts"
)
@router.get(
    "/",
    include_in_schema=False,
)
async def list_alerts(
    active_only: Optional[bool] = Query(default=None),
    repo: RateRepository = Depends(get_rate_repo)
):
    """Lista alertas"""
    alerts = await repo.get_all_alerts(active_only)
    return [_serialize_alert(a) for a in alerts]


@router.get(
    "/{alert_id}",
    summary="Get alert details",
    description="Returns details for a specific alert"
)
async def get_alert(
    alert_id: int,
    repo: RateRepository = Depends(get_rate_repo)
):
    """Busca detalhes de um alerta"""
    alert = await repo.get_alert(alert_id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found"
        )
    return _serialize_alert(alert)


@router.patch(
    "/{alert_id}",
    summary="Update alert",
    description="Updates an existing alert"
)
async def update_alert(
    alert_id: int,
    updates: Dict[str, Any],
    repo: RateRepository = Depends(get_rate_repo)
):
    """Atualiza alerta"""
    # Mapeia campos do frontend para o modelo
    field_map = {
        "name", "description", "condition_type", "threshold_value",
        "check_interval_seconds", "cooldown_seconds", "priority", "is_active",
        "notify_telegram", "notify_discord", "notify_email", "notify_webhook",
        "webhook_url",
    }
    clean = {k: v for k, v in updates.items() if k in field_map}

    if "base_currency" in updates or "quote_currency" in updates:
        base_code = updates.get("base_currency")
        quote_code = updates.get("quote_currency")
        if base_code:
            cur = await repo.get_currency(base_code)
            if cur:
                clean["base_currency_id"] = cur.id
        if quote_code:
            cur = await repo.get_currency(quote_code)
            if cur:
                clean["quote_currency_id"] = cur.id

    updated = await repo.update_alert(alert_id, clean)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found"
        )
    updated = await repo.get_alert(alert_id)
    return _serialize_alert(updated)


@router.delete(
    "/{alert_id}",
    summary="Delete alert",
    description="Deletes an alert permanently"
)
async def delete_alert(
    alert_id: int,
    repo: RateRepository = Depends(get_rate_repo)
):
    """Remove alerta"""
    deleted = await repo.delete_alert(alert_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found"
        )
    return {"status": "deleted", "id": alert_id}


@router.patch(
    "/{alert_id}/toggle",
    summary="Toggle alert status",
    description="Activates or deactivates an alert"
)
async def toggle_alert(
    alert_id: int,
    repo: RateRepository = Depends(get_rate_repo)
):
    """Alterna estado do alerta"""
    alert = await repo.toggle_alert(alert_id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found"
        )
    alert = await repo.get_alert(alert_id)
    return _serialize_alert(alert)


@router.get(
    "/{alert_id}/history",
    summary="Get alert history",
    description="Returns trigger history for an alert"
)
async def get_alert_history(
    alert_id: int,
    limit: int = Query(default=50, le=1000),
    repo: RateRepository = Depends(get_rate_repo)
):
    """Histórico de disparos do alerta"""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet"
    )
