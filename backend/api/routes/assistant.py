
import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
import structlog

from backend.assistant.chat import build_simulation, handle_chat
from backend.assistant.llm import llm as local_llm
from backend.assistant.rag import get_rag
from backend.storage.repository import RateRepository
from backend.api.dependencies import get_rate_repo

router = APIRouter(prefix="/assistant", tags=["Assistant"])

logger = structlog.get_logger()

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = Field(default=None, max_length=64)

class ChatResponse(BaseModel):
    reply: str
    intent: str
    simulation: Optional[Dict[str, Any]] = None
    prediction: Optional[Dict[str, Any]] = None
    plan: Optional[Dict[str, Any]] = None
    context: Optional[Dict[str, Any]] = None
    horizon_options: Optional[List[int]] = None
    llm_model: Optional[str] = None
    suggestions: List[str] = []
    sources: Optional[List[str]] = None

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
    result = await handle_chat(request.message, request.context, repo, session_id=request.session_id)
    try:
        await repo.save_chat_message(
            "user", request.message, intent=None, session_id=request.session_id
        )
        await repo.save_chat_message(
            "assistant", result.get("reply", ""), intent=result.get("intent"),
            session_id=request.session_id,
        )
    except Exception as e:
        logger.warning("assistant: falha ao salvar conversa no banco", error=str(e))
    return ChatResponse(**result)

@router.get("/info", summary="Status do assistente (LLM local, RAG e dados de fine-tuning)")
async def assistant_info(
    repo: RateRepository = Depends(get_rate_repo),
):
    try:
        chat_count = await repo.count_chat_messages()
    except Exception:
        chat_count = 0
    try:
        rates_count = await repo.count_rates()
    except Exception:
        rates_count = 0
    return {
        "llm": local_llm.info(),
        "rag": get_rag().stats(),
        "chat_messages": chat_count,
        "rates_stored": rates_count,
        "finetune_dataset_path": os.getenv(
            "ASSISTANT_DATASET_PATH", "data/finetune/assistant_dataset.jsonl"
        ),
        "finetune_script": "scripts/finetune_assistant.py",
    }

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
