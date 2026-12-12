
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from currency_tracker.assistant.chat import build_simulation, handle_chat
from currency_tracker.storage.repository import RateRepository
from currency_tracker.api.dependencies import get_rate_repo

router = APIRouter(prefix="/assistant", tags=["Assistant"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    reply: str
    intent: str
    simulation: Optional[Dict[str, Any]] = None
    prediction: Optional[Dict[str, Any]] = None
    context: Optional[Dict[str, Any]] = None
    horizon_options: Optional[List[int]] = None
    llm_model: Optional[str] = None
    suggestions: List[str] = []


class SimulateRequest(BaseModel):
    base_currency: str = Field(default="BRL", pattern="^[A-Z]{3}$")
    quote_currency: str = Field(..., pattern="^[A-Z]{3}$")
    amount: float = Field(..., gt=0)
    amount_in_quote: bool = False
    horizon_days: int = Field(default=7, ge=1, le=90)
    confidence_level: float = Field(default=0.95, ge=0.5, le=0.99)


@router.post("/chat", response_model=ChatResponse, summary="Conversar com o assistente de previsões")
async def chat(
    request: ChatRequest,
    repo: RateRepository = Depends(get_rate_repo),
):
    result = await handle_chat(request.message, request.context, repo)
    return ChatResponse(**result)


@router.post("/simulate", summary="Simular compra de moeda e projetar valorisation/desvalorização")
async def simulate(
    request: SimulateRequest,
    repo: RateRepository = Depends(get_rate_repo),
):
    try:
        return await build_simulation(
            repo,
            base=request.base_currency,
            quote=request.quote_currency,
            amount=request.amount,
            horizon_days=request.horizon_days,
            amount_in_quote=request.amount_in_quote,
            confidence_level=request.confidence_level,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation failed: {str(e)}",
        )
