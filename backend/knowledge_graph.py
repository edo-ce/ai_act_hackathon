from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from bs4 import BeautifulSoup
from rdflib import Graph, Literal, Namespace, RDF, RDFS

from . import config
from .ontology import ANNEX_III, CONDITIONS, ART86_EID

CIV = Namespace("https://clarity86.eu/ontology#")
AKN = Namespace("https://clarity86.eu/akn/")
_AKN_NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"


_AKN_PROVISION_LABELS: Dict[str, str] = {
    "chp_IX__sec_4__art_86__para_1__subpara_1": "Art. 86(1) – right to explanation",
    "chp_III__sec_1__art_6__para_2__subpara_1": "Art. 6(2) – Annex III high-risk systems",
    "chp_III__sec_1__art_6__para_3__subpara_1": "Art. 6(3) – derogation from high-risk classification",
    "chp_III__sec_5__art_49__para_1__subpara_1": "Art. 49(1) – EU database registration requirement",
    "rec_29":  "Recital 29 – adverse impact / behavioural distortion",
    "rec_171": "Recital 171 – right to obtain an explanation",
}


_CONDITION_PROVISIONS: Dict[str, List[str]] = {
    "c1": [
        "chp_IX__sec_4__art_86__para_1__subpara_1",
        "rec_171",
    ],
    "c2": [
        "chp_IX__sec_4__art_86__para_1__subpara_1",
        "rec_171",
    ],
    "c3": [
        "chp_III__sec_1__art_6__para_2__subpara_1",
        "chp_III__sec_1__art_6__para_3__subpara_1",
        "chp_III__sec_5__art_49__para_1__subpara_1",
    ],
    "c4": [
        "chp_IX__sec_4__art_86__para_1__subpara_1",
        "rec_171",
    ],
    "c5": [
        "chp_IX__sec_4__art_86__para_1__subpara_1",
        "rec_171",
        "rec_29",
    ],
}


def _parse_ai_act(path) -> Dict[str, str]:
    if not path.exists():
        return {}
    tree = ET.parse(str(path))
    root = tree.getroot()

    def _text(elem) -> str:
        return " ".join("".join(elem.itertext()).replace("\xa0", " ").split())

    texts: Dict[str, str] = {}
    targets = set(_AKN_PROVISION_LABELS)
    for elem in root.iter():
        eid = elem.get("eId", "")
        if eid in targets:
            texts[eid] = _text(elem)[:500]
    return texts


_GENERIC_WORDS = {
    "right", "rights", "freedom", "freedoms", "fundamental", "person", "persons",
    "people", "protection", "respect", "principle", "principles", "european",
    "union", "national", "laws", "general", "provisions", "good",
}


@dataclass(frozen=True)
class FundamentalRight:
    """A single article of the Charter of Fundamental Rights."""

    article: str
    title: str
    anchor: str
    keywords: List[str]


def _parse_charter(path) -> List[FundamentalRight]:
    """Extract (article, title) pairs from the Charter HTML."""
    rights: List[FundamentalRight] = []
    if not path.exists():
        return rights

    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="ignore"),
                         "html.parser")
    paragraphs = soup.find_all("p")
    for idx, p in enumerate(paragraphs):
        if p.get("class") and "ti-art" in p.get("class"):
            article = p.get_text(strip=True)
            anchor = p.get("id", "")
            title = ""
            for nxt in paragraphs[idx + 1: idx + 3]:
                cls = nxt.get("class") or []
                if "sti-art" in cls:
                    title = nxt.get_text(strip=True)
                    break
            if title:
                keywords = [w for w in title.lower().replace(",", " ").split()
                            if len(w) > 3 and w not in _GENERIC_WORDS]
                rights.append(FundamentalRight(article, title, anchor, keywords))
    return rights


def _load_art49_registry(path) -> List[str]:
    """Read the mock Article 49 registry of registered high-risk AI systems."""
    if not path.exists():
        return []
    return [line.strip() for line in
            path.read_text(encoding="utf-8", errors="ignore").splitlines()
            if line.strip()]


class KnowledgeGraph:
    """Builds and exposes the RDF graph."""

    def __init__(self) -> None:
        self.graph = Graph()
        self.graph.bind("civ", CIV)
        self.graph.bind("akn", AKN)
        self.rights: List[FundamentalRight] = _parse_charter(config.CHARTER_HTML)
        self.registry: List[str] = _load_art49_registry(config.ART49_DB)
        self.akn_provisions: Dict[str, str] = _parse_ai_act(config.AI_ACT_XML)
        self._build()

    def _build(self) -> None:
        g = self.graph

        # The article itself.
        art86 = AKN[ART86_EID]
        g.add((art86, RDF.type, CIV.Article))
        g.add((art86, RDFS.label, Literal("Article 86 - Right to explanation "
                                          "of individual decision-making")))

        # Conditions.
        for cond in CONDITIONS:
            node = CIV[cond.id]
            g.add((node, RDF.type, CIV.Condition))
            g.add((node, RDFS.label, Literal(cond.title)))
            g.add((node, CIV.derivesFrom, art86))
            g.add((node, CIV.legalText, Literal(cond.legal_text)))

        # Annex III categories.
        for cat in ANNEX_III:
            node = CIV[f"annexIII_{cat.key}"]
            g.add((node, RDF.type, CIV.AnnexIIICategory))
            g.add((node, RDFS.label, Literal(cat.title)))
            g.add((node, CIV.point, Literal(cat.point)))
            g.add((node, CIV.excludedByArt86, Literal(cat.excluded_by_art86)))
            for ex in cat.examples:
                g.add((node, CIV.example, Literal(ex)))

        # Charter fundamental rights.
        for right in self.rights:
            node = CIV[f"right_{right.anchor or right.article.replace(' ', '_')}"]
            g.add((node, RDF.type, CIV.FundamentalRight))
            g.add((node, RDFS.label, Literal(f"{right.article} - {right.title}")))
            g.add((node, CIV.charterArticle, Literal(right.article)))

        # Article 49 registry (mock high-risk AI system database).
        for name in self.registry:
            node = CIV[f"system_{name.replace(' ', '_')}"]
            g.add((node, RDF.type, CIV.RegisteredHighRiskSystem))
            g.add((node, RDFS.label, Literal(name)))

        # AI Act provisions (verbatim paragraph/recital texts from aiAct.xml).
        for eid, text in self.akn_provisions.items():
            label = _AKN_PROVISION_LABELS.get(eid, eid)
            pnode = AKN[eid]
            g.add((pnode, RDF.type, CIV.AknProvision))
            g.add((pnode, RDFS.label, Literal(label)))
            g.add((pnode, CIV.provisionText, Literal(text)))

        # Link each condition to its supporting provisions.
        for cid, eids in _CONDITION_PROVISIONS.items():
            cond_node = CIV[cid]
            for eid in eids:
                if eid in self.akn_provisions:
                    g.add((cond_node, CIV.supportedBy, AKN[eid]))

    def annex_keys(self) -> List[str]:
        return [c.key for c in ANNEX_III]

    def match_fundamental_right(self, text: str) -> Optional[FundamentalRight]:
        if not text:
            return None
        tokens = {w for w in text.lower().replace(",", " ").split()
                  if w not in _GENERIC_WORDS}
        best, best_score = None, 0
        for right in self.rights:
            score = len(tokens.intersection(right.keywords))
            if score > best_score:
                best, best_score = right, score
        return best if best_score > 0 else None

    def provisions_for_condition(self, cid: str) -> List[Tuple[str, str]]:
        result: List[Tuple[str, str]] = []
        for eid in _CONDITION_PROVISIONS.get(cid, []):
            if eid in self.akn_provisions:
                result.append((_AKN_PROVISION_LABELS[eid], self.akn_provisions[eid]))
        return result

    def is_registered_system(self, name: str) -> bool:
        if not name:
            return False
        name_l = name.lower()
        return any(name_l in s.lower() or s.lower() in name_l
                   for s in self.registry)

    def find_registered_system_in_text(self, text: str) -> Optional[str]:
        if not text:
            return None
        text_l = text.lower()
        for s in self.registry:
            if s.lower() in text_l:
                return s
        return None

    def stats(self) -> Dict[str, int]:
        return {
            "triples": len(self.graph),
            "conditions": len(CONDITIONS),
            "annex_iii_categories": len(ANNEX_III),
            "fundamental_rights": len(self.rights),
            "registered_systems": len(self.registry),
            "akn_provisions": len(self.akn_provisions),
        }

    def serialize_ttl(self) -> str:
        return self.graph.serialize(format="turtle")


_KG: Optional[KnowledgeGraph] = None


def get_kg() -> KnowledgeGraph:
    global _KG
    if _KG is None:
        _KG = KnowledgeGraph()
    return _KG
