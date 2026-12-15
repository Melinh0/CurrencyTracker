import os
import re
import unicodedata
from typing import Any, Dict, List, Optional

import structlog

from backend.assistant.knowledge import KNOWLEDGE_DOCS

logger = structlog.get_logger()


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text or "")
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower().strip()


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", _normalize(text))


def _split_chunks(text: str, max_len: int = 700) -> List[str]:
    paragraphs = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    chunks: List[str] = []
    for para in paragraphs:
        if len(para) <= max_len:
            chunks.append(para)
            continue
        sentences = re.split(r"(?<=[.!?])\s+", para)
        current = ""
        for sent in sentences:
            if current and len(current) + len(sent) + 1 > max_len:
                chunks.append(current.strip())
                current = sent
            else:
                current = f"{current} {sent}".strip()
        if current:
            chunks.append(current.strip())
    return chunks or [text]


class RAGIndex:
    def __init__(self, top_k: Optional[int] = None, min_score: Optional[float] = None):
        self.top_k = int(top_k if top_k is not None else os.getenv("RAG_TOP_K", "4"))
        self.min_score = float(min_score if min_score is not None else os.getenv("RAG_MIN_SCORE", "0.12"))
        self.chunks: List[Dict[str, Any]] = []
        self._vectorizer = None
        self._matrix = None
        self._build()

    def _build(self) -> None:
        for doc in KNOWLEDGE_DOCS:
            for i, chunk in enumerate(_split_chunks(doc["text"])):
                self.chunks.append({
                    "id": f"{doc['id']}#{i}",
                    "title": doc["title"],
                    "text": chunk,
                })
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer

            def _analyzer(text: str) -> List[str]:
                toks = _tokenize(text)
                bigrams = [f"{a} {b}" for a, b in zip(toks, toks[1:])]
                return toks + bigrams

            self._vectorizer = TfidfVectorizer(analyzer=_analyzer, min_df=1)
            self._matrix = self._vectorizer.fit_transform([c["text"] for c in self.chunks])
            self._backend = "tfidf"
        except Exception as e:
            logger.warning("rag: sklearn indisponível, usando busca por tokens", error=str(e))
            self._vectorizer = None
            self._matrix = None
            self._backend = "token-overlap"
        logger.info("rag index built", chunks=len(self.chunks), backend=self._backend)

    def _score_overlap(self, query_tokens: List[str], chunk_text: str) -> float:
        chunk_tokens = set(_tokenize(chunk_text))
        if not query_tokens or not chunk_tokens:
            return 0.0
        hits = sum(1 for t in set(query_tokens) if t in chunk_tokens)
        return hits / (len(set(query_tokens)) ** 0.5 * len(chunk_tokens) ** 0.25 + 1e-9)

    def retrieve(
        self,
        query: str,
        k: Optional[int] = None,
        min_score: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        k = k or self.top_k
        min_score = self.min_score if min_score is None else min_score
        if not self.chunks or not query:
            return []
        if self._matrix is not None:
            qv = self._vectorizer.transform([query])
            scores = (qv @ self._matrix.T).toarray()[0]
            ranked = sorted(
                ((float(scores[i]), i) for i in range(len(self.chunks))),
                key=lambda x: x[0],
                reverse=True,
            )
        else:
            q_tokens = _tokenize(query)
            ranked = sorted(
                ((self._score_overlap(q_tokens, c["text"]), i) for i, c in enumerate(self.chunks)),
                key=lambda x: x[0],
                reverse=True,
            )
        results = []
        for score, i in ranked[:k]:
            if score < min_score:
                continue
            c = self.chunks[i]
            results.append({"score": round(score, 4), "title": c["title"], "text": c["text"], "id": c["id"]})
        return results

    def context_for(
        self,
        query: str,
        k: Optional[int] = None,
        min_score: Optional[float] = None,
    ) -> str:
        hits = self.retrieve(query, k=k, min_score=min_score)
        if not hits:
            return ""
        lines = ["Base de conhecimento do CurrencyTracker (trechos relevantes):"]
        for h in hits:
            lines.append(f"- [{h['title']}] {h['text']}")
        return "\n".join(lines)

    def stats(self) -> Dict[str, Any]:
        return {
            "chunks": len(self.chunks),
            "documents": len(KNOWLEDGE_DOCS),
            "top_k": self.top_k,
            "min_score": self.min_score,
            "backend": self._backend,
        }


_rag: Optional[RAGIndex] = None


def get_rag() -> RAGIndex:
    global _rag
    if _rag is None:
        _rag = RAGIndex()
    return _rag
