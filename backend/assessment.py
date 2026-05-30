from __future__ import annotations

from typing import Any, Dict, List

from .knowledge_graph import get_kg
from .llm import get_llm
from .ontology import ANNEX_III, CONDITIONS, CONDITIONS_BY_ID, ART86_PARA1
from .reasoner import Reasoner
from .references import get_reference

_VALID = {"yes": True, "no": False, "unclear": None}


def _annex_list_str() -> str:
    return "\n".join(f"  {c.key} -> {c.title}"
                     f"{'  [EXCLUDED by Art.86]' if c.excluded_by_art86 else ''}"
                     for c in ANNEX_III)


def assess_scenario(scenario: str, clarifications: str = "") -> Dict[str, Any]:
    """Run the full 5-condition LLM+KG assessment."""
    kg = get_kg()
    llm = get_llm()
    reasoner = Reasoner(kg)

    facts = llm.extract_facts(scenario, clarifications, _annex_list_str())
    summary = facts.get("summary", scenario[:200])

    results: List[Dict[str, Any]] = []
    for cond in CONDITIONS:
        kg_ctx = reasoner.kg_context_for(cond.id, facts)

        if cond.id == "c3":
            c3_bool, system_name = reasoner.c3_symbolic_verdict(facts, scenario)
            verdict = "yes" if c3_bool else "no"
            if c3_bool:
                explanation = f'System "{system_name}" in article 49 database'
            else:
                explanation = f'System "{system_name}" not in article 49 database'
            rationale = explanation
            confidence = None
        else:
            neural = llm.assess_condition(
                cond.id, legal_text=cond.legal_text, scenario=scenario,
                clarifications=clarifications, kg_context=kg_ctx.context)
            verdict = str(neural.get("verdict", "unclear")).lower()
            if verdict not in ("yes", "no", "unclear"):
                verdict = "unclear"
            confidence = round(float(neural.get("confidence", 0.0) or 0.0), 2)
            rationale = neural.get("rationale", "")

        reference = get_reference(cond.reference_id)
        if cond.id != "c3":
            explanation = llm.explain(
                title=cond.title, legal_text=cond.legal_text,
                verdict=verdict, rationale=rationale,
                reference=f"{reference['source']}: {reference['snippet']}",
                summary=summary)

        result: Dict[str, Any] = {
            "id": cond.id,
            "short": cond.short,
            "title": cond.title,
            "icon": cond.icon,
            "legal_text": cond.legal_text,
            "valid": _VALID.get(verdict),
            "verdict": verdict,
            "rationale": rationale,
            "kg_grounding": kg_ctx.grounding,
            "reference": reference,
            "explanation": explanation,
        }
        if confidence is not None:
            result["confidence"] = confidence
        results.append(result)

    overall = _aggregate(results)
    return {
        "summary": summary,
        "facts": facts,
        "conditions": results,
        "overall": overall,
        "article": {"id": "Article 86", "text": ART86_PARA1},
    }


def _aggregate(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The right exists only if ALL five conditions are satisfied."""
    verdicts = [r["valid"] for r in results]
    if all(v is True for v in verdicts):
        status, headline = "applies", (
            "Based on your situation, Article 86 likely gives you the right to a "
            "clear explanation of the AI-supported decision.")
    elif any(v is False for v in verdicts):
        failed = [r["short"] for r in results if r["valid"] is False]
        status, headline = "does_not_apply", (
            "Article 86 likely does not apply, because this requirement is not "
            f"met: {', '.join(failed)}.")
    else:
        status, headline = "uncertain", (
            "Your situation is borderline - some conditions could not be clearly "
            "determined. Consider adding more detail or seeking advice.")
    return {
        "status": status,
        "headline": headline,
        "satisfied": sum(1 for v in verdicts if v is True),
        "total": len(results),
    }
