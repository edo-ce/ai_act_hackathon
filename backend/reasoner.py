from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from .knowledge_graph import KnowledgeGraph
from .ontology import ANNEX_III_BY_KEY


@dataclass
class KGContext:
    context: str
    grounding: str


class Reasoner:
    def __init__(self, kg: KnowledgeGraph) -> None:
        self.kg = kg

    def kg_context_for(self, cid: str, facts: Dict[str, Any]) -> KGContext:
        return getattr(self, f"_{cid}")(facts)

    def _provisions_block(self, cid: str) -> str:
        """Format AI Act provisions for *cid* as a compact context block."""
        provisions = self.kg.provisions_for_condition(cid)
        if not provisions:
            return ""
        lines = ["\nRelevant AI Act provisions (verbatim):"]
        for label, text in provisions:
            lines.append(f"  [{label}]: {text[:400]}")
        return "\n".join(lines)

    # -- C1: existence of a "decision" -------------------------------------
    def _c1(self, _f: Dict[str, Any]) -> KGContext:
        base = ("Condition C1 requires a 'decision' = an opinion/position with "
                "binding character (SCHUFA, C-634/21) affecting the citizen.")
        return KGContext(
            context=base + self._provisions_block("c1"),
            grounding="'Decision' under Art. 86(1) / SCHUFA C-634/21",
        )

    # -- C2: decision based on the AI system's output ----------------------
    def _c2(self, _f: Dict[str, Any]) -> KGContext:
        base = ("Condition C2 - 'based on output' covers both decisions based solely "
                "on automated processing and those with human-in-the-loop safeguards.")
        return KGContext(
            context=base + self._provisions_block("c2"),
            grounding="'Based on output' under Art. 86(1)",
        )

    # -- C3: system within scope (Article 49 database search) ---------------
    def _c3(self, f: Dict[str, Any]) -> KGContext:
        key = (f.get("annex_iii_category") or "").strip()
        name = f.get("ai_system_name") or ""
        registered = self.kg.is_registered_system(name)

        if registered:
            base = ("Condition C3 - system found in the Art. 49/71 registration "
                    "database; within the scope of Art. 86.")
        elif key and key in ANNEX_III_BY_KEY:
            cat = ANNEX_III_BY_KEY[key]
            excluded_note = (" This point is EXCLUDED from Art. 86 scope."
                             if cat.excluded_by_art86 else "")
            base = (f"Annex III point {cat.point} ({cat.title})."
                    f" Excluded from Art. 86 scope: {cat.excluded_by_art86}.{excluded_note}")
        else:
            base = ("Condition C3 - scope requires an Annex III system (not point 2, "
                    "not Art. 6(3)-exempt) registered in the Art. 49 database. "
                    "No registry match or Annex III category could be determined.")

        grounding = (
            "Art. 49/71 database registration" if registered
            else (f"Annex III point {ANNEX_III_BY_KEY[key].point} - {ANNEX_III_BY_KEY[key].title}"
                  if key and key in ANNEX_III_BY_KEY
                  else "Art. 49 database / Annex III")
        )
        return KGContext(
            context=base + self._provisions_block("c3"),
            grounding=grounding,
        )

    def c3_symbolic_verdict(self, facts: Dict[str, Any],
                            scenario: str = "") -> tuple:
        text = f"{scenario} {facts.get('ai_system_name') or ''}".strip()
        matched = self.kg.find_registered_system_in_text(text)
        if matched:
            return True, matched
        display = facts.get("ai_system_name") or "the AI system"
        return False, display

    # -- C4: legal effects or similarly significant effect -----------------
    def _c4(self, _f: Dict[str, Any]) -> KGContext:
        base = ("Condition C4 requires legal effects OR a similarly significant "
                "effect on the person (SCHUFA, C-634/21: socio-economic harms "
                "that materially affect autonomy and economic freedom).")
        return KGContext(
            context=base + self._provisions_block("c4"),
            grounding="Legal/significant effect under Art. 86(1)",
        )

    # -- C5: adverse impact on health, safety or fundamental rights ---------
    def _c5(self, f: Dict[str, Any]) -> KGContext:
        interest = f.get("impacted_interest") or ""
        right = self.kg.match_fundamental_right(interest) if interest else None
        base = ("Condition C5 requires an adverse impact on health, safety or a "
                "Charter fundamental right (the citizen's own assessment counts).")
        if right:
            base = f"{base} Matched Charter right: {right.article} - {right.title}."
            grounding = f"Charter {right.article} - {right.title}"
        elif interest:
            base = f"{base} Reported interest: '{interest}' (no exact Charter match)."
            grounding = "Health / safety / fundamental rights"
        else:
            grounding = "Health / safety / fundamental rights"
        return KGContext(
            context=base + self._provisions_block("c5"),
            grounding=grounding,
        )
