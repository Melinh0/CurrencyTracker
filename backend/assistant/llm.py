import os
import re
import time
from typing import Any, Dict, List, Optional

import httpx
import structlog

logger = structlog.get_logger()

_SYSTEM_TEMPLATE = (
    "Você é o assistente do CurrencyTracker, um aplicativo brasileiro de "
    "monitoramento e previsão de câmbio (moedas em relação ao Real, BRL). "
    "Você roda em um modelo pequeno local via Ollama. Seu contexto combina: "
    "RAG (base de conhecimento do app), CAG (snapshot em cache de mercado, "
    "previsões e oportunidades) e KAG (fatos de um grafo de conhecimento sobre "
    "moedas, renda fixa e páginas do app). "
    "REGRAS OBRIGATÓRIAS: "
    "1) Responda sempre em português do Brasil, em 1 a 3 frases curtas, respondendo "
    "diretamente à pergunta do usuário (nunca repita os exemplos de frases). "
    "2) Use somente números e fatos presentes no contexto; nunca invente cotações, "
    "taxas ou nomes de ativos. "
    "3) NUNCA afirme que algo vai acontecer: não diga 'vai subir', 'vai disparar' ou "
    "'é verdade'. Diga 'a tendência projetada pelo modelo é...' ou 'o intervalo de "
    "confiança indica...'. Previsões não são garantia. "
    "4) Para pedidos de plano de investimento com pouco dinheiro, resuma o melhor "
    "ativo do contexto e lembre que a página Oportunidades mostra o ranking completo. "
    "5) Se o usuário falar de dinheiro guardado em outra moeda, explique o risco "
    "cambial e sugira simular a conversão para reais (ex.: 'Simule 100 euros para 30 "
    "dias'). "
    "6) Se não souber responder, diga que seu foco é o CurrencyTracker (cotações, "
    "previsões, simulações, planos, alertas e renda passiva) e sugira uma pergunta "
    "concreta. Nunca peça desculpas longas nem diga que é um modelo de IA."
)

_REFUSAL_RE = re.compile(
    r"(n[ãa]o (posso|consigo)|i can'?t|i'?m unable|as an ai|como modelo de linguagem|"
    r"desculpe, mas n[ãa]o|sorry)", re.IGNORECASE
)

def _is_degenerate(text: str) -> bool:
    if not text:
        return True
    t = text.strip()
    if len(t) < 20:
        return True
    if _REFUSAL_RE.search(t):
        return True
    return False

class LocalLLM:
    def __init__(self) -> None:
        self.enabled = os.getenv("ENABLE_LOCAL_LLM", "true").strip().lower() in ("1", "true", "yes")
        self.url = os.getenv("LOCAL_LLM_URL", "http://127.0.0.1:11434").rstrip("/")
        self.model = os.getenv("LOCAL_LLM_MODEL", "qwen2.5:0.5b")
        self.timeout = float(os.getenv("LOCAL_LLM_TIMEOUT_SECONDS", "30"))
        self._available: Optional[bool] = None
        self._last_check: float = 0.0

    def _probe(self) -> bool:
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

    async def complete(
        self,
        user_message: str,
        extra_context: str = "",
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        if not self._probe():
            return None

        system = _SYSTEM_TEMPLATE
        if extra_context:
            system = f"{system}\n\nContexto atual do sistema:\n{extra_context}"

        messages: List[Dict[str, str]] = [{"role": "system", "content": system}]
        for item in (history or [])[-10:]:
            role = item.get("role")
            content = (item.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_message})

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.25, "top_p": 0.9, "num_predict": 384},
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(f"{self.url}/api/chat", json=payload)
            if resp.status_code != 200:
                logger.warning("local llm erro http", status=resp.status_code, model=self.model)
                return None
            content = (resp.json().get("message") or {}).get("content", "").strip()
            if _is_degenerate(content):
                logger.info("local llm resposta degenerada descartada", model=self.model, preview=content[:80])
                return None
            return content or None
        except Exception as e:
            logger.warning("local llm falhou", error=str(e), model=self.model)
            self._available = False
            self._last_check = time.monotonic()
            return None

    def info(self) -> Dict[str, Any]:
        return {"enabled": self.enabled, "model": self.model, "url": self.url}

llm = LocalLLM()
