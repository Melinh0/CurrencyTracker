# ============================================
# CurrencyTracker - LLM local opcional (Ollama)
# ============================================
# Camada de LLM pequena e local usada pelo assistente para respostas
# conversacionais. O parser deterministico (regex) continua respondendo
# por previsoes/simulacoes; o LLM entra quando ha espaco para conversa.
# Se o Ollama estiver indisponivel, o sistema cai para os templates
# normais (fallback transparente, sem quebrar nada).

import os
import time
from typing import Any, Dict, Optional

import httpx
import structlog

logger = structlog.get_logger()

_SYSTEM_TEMPLATE = (
    "Você é o assistente do CurrencyTracker, um aplicativo brasileiro de "
    "monitoramento e previsão de câmbio (moedas em relação ao Real, BRL). "
    "Você roda em um modelo pequeno local via Ollama. "
    "Responda sempre em português do Brasil, de forma curta, clara e amigável "
    "(no máximo 4 frases), sem inventar números ou cotações. "
    "O usuário pode: simular a compra de um valor em uma moeda (ex.: dólar, euro) "
    "e ver se ela tende a valorizar ou desvalorizar; pedir a previsão de uma moeda "
    "para N dias; e criar alertas de cotação na página de Alertas. "
    "Se a pergunta for sobre previsão ou simulação, oriente o usuário a escrever, "
    "por exemplo: \"Comprei R$ 1.000 em dólar. Vai valorizar em 7 dias?\"."
)


class LocalLLM:
    """Cliente leve para o Ollama (HTTP API) com circuit breaker."""

    def __init__(self) -> None:
        self.enabled = os.getenv("ENABLE_LOCAL_LLM", "true").strip().lower() in ("1", "true", "yes")
        self.url = os.getenv("LOCAL_LLM_URL", "http://127.0.0.1:11434").rstrip("/")
        self.model = os.getenv("LOCAL_LLM_MODEL", "qwen2.5:0.5b")
        self.timeout = float(os.getenv("LOCAL_LLM_TIMEOUT_SECONDS", "30"))
        self._available: Optional[bool] = None
        self._last_check: float = 0.0

    def _probe(self) -> bool:
        """Verifica se o Ollama esta respondendo (cacheia por 60s)."""
        if not self.enabled:
            return False
        now = time.monotonic()
        if self._available is not None and now - self._last_check < 60:
            return self._available
        try:
            resp = httpx.get(f"{self.url}/api/tags", timeout=2.0)
            self._available = resp.status_code == 200
        except Exception:
            self._available = False
        self._last_check = now
        if not self._available:
            logger.info("local llm indisponivel", url=self.url)
        return self._available

    async def complete(self, user_message: str, extra_context: str = "") -> Optional[str]:
        """Gera uma resposta com o LLM local. Retorna None se indisponivel."""
        if not self._probe():
            return None

        system = _SYSTEM_TEMPLATE
        if extra_context:
            system = f"{system}\n\nContexto atual do sistema:\n{extra_context}"

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_message},
            ],
            "stream": False,
            "options": {"temperature": 0.5, "num_predict": 320},
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(f"{self.url}/api/chat", json=payload)
            if resp.status_code != 200:
                logger.warning("local llm erro http", status=resp.status_code, model=self.model)
                return None
            content = (resp.json().get("message") or {}).get("content", "").strip()
            return content or None
        except Exception as e:
            logger.warning("local llm falhou", error=str(e), model=self.model)
            self._available = False  # circuit breaker: tenta de novo em 60s
            self._last_check = time.monotonic()
            return None

    def info(self) -> Dict[str, Any]:
        return {"enabled": self.enabled, "model": self.model, "url": self.url}


# Singleton
llm = LocalLLM()
