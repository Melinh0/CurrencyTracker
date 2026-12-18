import re
import unicodedata
from typing import Dict, List, Optional, Set

from backend.config.investments import get_profile
from backend.config.opportunities import ASSETS

NODE_CURRENCY = "currency"
NODE_INSTRUMENT = "instrument"
NODE_CONCEPT = "concept"
NODE_PAGE = "page"

PAGES = [
    {"id": "page-overview", "label": "Visão Geral", "about": "cotações ao vivo das moedas em reais"},
    {"id": "page-predictions", "label": "Previsões", "about": "projeção da cotação com modelos e intervalo de confiança"},
    {"id": "page-opportunities", "label": "Oportunidades", "about": "ativos baratos de baixo risco com projeção de compra e venda"},
    {"id": "page-investments", "label": "Renda Passiva", "about": "opções de renda passiva por moeda e simulador"},
    {"id": "page-assistant", "label": "Assistente", "about": "chat com simulações, previsões e planos"},
]

CONCEPTS = [
    {"id": "concept-cdi", "label": "CDI", "about": "taxa de referência da renda fixa brasileira"},
    {"id": "concept-fgc", "label": "FGC", "about": "garante depósitos em bancos brasileiros até R$ 250 mil"},
    {"id": "concept-tbill", "label": "T-Bill", "about": "título de curto prazo do Tesouro americano"},
    {"id": "concept-etf-monetario", "label": "ETF monetário", "about": "fundo cotado em bolsa que acompanha a taxa overnight"},
    {"id": "concept-cambio", "label": "Câmbio", "about": "preço de uma moeda em outra; afeta investimentos no exterior"},
]

class KnowledgeGraph:

    def __init__(self):
        self.nodes: Dict[str, Dict] = {}
        self.edges: List[Dict] = []
        self._build()

    def _add_node(self, node_id: str, kind: str, label: str, about: str = ""):
        self.nodes[node_id] = {"id": node_id, "kind": kind, "label": label, "about": about}

    def _add_edge(self, src: str, rel: str, dst: str, value: str = ""):
        self.edges.append({"src": src, "rel": rel, "dst": dst, "value": value})

    def _build(self):
        for page in PAGES:
            self._add_node(page["id"], NODE_PAGE, page["label"], page["about"])
        for concept in CONCEPTS:
            self._add_node(concept["id"], NODE_CONCEPT, concept["label"], concept["about"])
        for asset in ASSETS:
            node_id = f"asset-{asset['id']}"
            self._add_node(
                node_id, NODE_INSTRUMENT, asset["name"],
                f"{asset['kind']} em {asset['currency']}, risco {asset['risk']}, "
                f"liquidez {asset['liquidity']}, cerca de {asset['yield_pct']}% ao ano",
            )
            cur_node = f"currency-{asset['currency']}"
            self._add_edge(cur_node, "oferece", node_id)
            self._add_edge(node_id, "rende", "concept-cambio" if asset["currency"] != "BRL" else "concept-cdi",
                           f"{asset['yield_pct']}% ao ano")
            self._add_edge(node_id, "risco", "concept-fgc" if asset["currency"] == "BRL" else "concept-tbill")
            self._add_edge(node_id, "aparece_em", "page-opportunities")
            if asset.get("ticker"):
                self._add_edge(node_id, "coletado_de", f"symbol-{asset['ticker']}")

        for code in ("BRL", "USD", "EUR", "GBP", "JPY", "CHF"):
            cur_node = f"currency-{code}"
            if cur_node not in self.nodes:
                self._add_node(cur_node, NODE_CURRENCY, code)
            self._add_edge(cur_node, "cotado_em", "page-overview")
            self._add_edge(cur_node, "projetado_em", "page-predictions")
            profile = get_profile(code)
            for instrument in profile["instruments"]:
                node_id = f"fi-{instrument['id']}"
                if node_id not in self.nodes:
                    self._add_node(
                        node_id, NODE_INSTRUMENT, instrument["name"],
                        f"{instrument['yield_basis']}, risco {instrument['risk']}, "
                        f"liquidez {instrument['liquidity']}, mínimo {instrument['minimum']}",
                    )
                self._add_edge(cur_node, "oferece", node_id)
                self._add_edge(node_id, "rende", "concept-cdi" if code == "BRL" else "concept-cambio",
                               f"{instrument['reference_yield_pct']}% ao ano")
                self._add_edge(node_id, "aparece_em", "page-investments")
                if instrument["risk"] == "zero" and code == "BRL":
                    self._add_edge(node_id, "garantido_por", "concept-fgc")

    def facts_for_currency(self, code: str) -> List[str]:
        facts = []
        cur_node = f"currency-{code.upper()}"
        for edge in self.edges:
            if edge["src"] != cur_node and edge["dst"] != cur_node:
                continue
            other = self.nodes.get(edge["dst"] if edge["src"] == cur_node else edge["src"], {})
            label = other.get("label", edge["dst"])
            value = edge["value"]
            fact = f"{label} {REL_LABELS_PT.get(edge['rel'], edge['rel'])}"
            if value:
                fact += f" ({value})"
            facts.append(fact)
        return facts

    def facts_for_query(self, question: str, limit: int = 12) -> List[str]:
        tokens = set(normalize(question).split())
        if not tokens:
            return []
        scored: Dict[str, int] = {}
        for node_id, node in self.nodes.items():
            hay = normalize(node["label"] + " " + node["about"])
            score = sum(1 for t in tokens if len(t) > 2 and t in hay)
            if score:
                scored[node_id] = score
        facts = []
        for node_id in sorted(scored, key=scored.get, reverse=True)[:limit]:
            node = self.nodes[node_id]
            facts.append(f"{node['label']}: {node['about']}")
            for edge in self.edges:
                if edge["src"] == node_id or edge["dst"] == node_id:
                    other = self.nodes.get(edge["dst"] if edge["src"] == node_id else edge["src"], {})
                    if other:
                        rel = REL_LABELS_PT.get(edge["rel"], edge["rel"])
                        value = f" ({edge['value']})" if edge["value"] else ""
                        facts.append(f"{node['label']} {rel} {other['label']}{value}")
        return facts[:limit * 2]

    def instruments_for_currency(self, code: str) -> List[str]:
        cur_node = f"currency-{code.upper()}"
        names = []
        for edge in self.edges:
            if edge["src"] == cur_node and edge["rel"] == "oferece":
                node = self.nodes.get(edge["dst"], {})
                if node:
                    names.append(node["label"])
        return names

REL_LABELS_PT = {
    "oferece": "tem como opção",
    "rende": "rende via",
    "risco": "protegido por",
    "garantido_por": "garantido por",
    "aparece_em": "aparece na página",
    "cotado_em": "cotado na página",
    "projetado_em": "projetado na página",
    "coletado_de": "preço coletado de",
}

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text or "")
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower().strip()

_graph: Optional[KnowledgeGraph] = None

def get_knowledge_graph() -> KnowledgeGraph:
    global _graph
    if _graph is None:
        _graph = KnowledgeGraph()
    return _graph
