from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional

from . import config, prompts

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


def _extract_json(text: str) -> Optional[Any]:
    """Pull the first JSON object/array out of a model response."""
    if not text:
        return None
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"(\{.*\}|\[.*\])", text, flags=re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return None
    return None


class LLMClient:

    def __init__(self) -> None:
        self.enabled = config.LLM_ENABLED and OpenAI is not None
        self.model = config.OPENAI_MODEL
        self._client = None
        if self.enabled:
            try:
                self._client = OpenAI(api_key=config.OPENAI_API_KEY)
            except Exception:
                self.enabled = False

    def _chat(self, system: str, user: str) -> str:
        if not self.enabled or self._client is None:
            return ""
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as exc:  # network / auth / model errors -> fallback
            print(f"[llm] call failed, falling back: {exc}")
            return ""

    def extract_facts(self, scenario: str, clarifications: str,
                      annex_list: str) -> Dict[str, Any]:
        raw = self._chat(
            prompts.EXTRACTION_SYSTEM,
            prompts.render_extraction(scenario, clarifications, annex_list),
        )
        data = _extract_json(raw)
        if isinstance(data, dict):
            return data
        return self._fallback_facts(scenario, clarifications)

    def clarify(self, scenario: str, facts: Dict[str, Any]) -> Dict[str, Any]:
        raw = self._chat(
            prompts.CLARIFY_SYSTEM,
            prompts.render_clarify(scenario, json.dumps(facts, ensure_ascii=False)),
        )
        data = _extract_json(raw)
        if isinstance(data, dict) and "needs_clarification" in data:
            return data
        return self._fallback_clarify(facts)

    def assess_condition(self, cid: str, *, legal_text: str, scenario: str,
                         clarifications: str, kg_context: str) -> Dict[str, Any]:
        raw = self._chat(
            "You are an EU AI Act Article 86 condition assessor. Return STRICT JSON.",
            prompts.render_condition_prompt(
                cid, legal_text=legal_text, scenario=scenario,
                clarifications=clarifications, kg_context=kg_context),
        )
        data = _extract_json(raw)
        if isinstance(data, dict) and "verdict" in data:
            return data
        return {"verdict": "unclear", "confidence": 0.0,
                "rationale": "(no LLM output - symbolic verdict used)"}

    def explain(self, *, title: str, legal_text: str, verdict: str, rationale: str,
                reference: str, summary: str) -> str:
        raw = self._chat(
            prompts.EXPLAIN_SYSTEM,
            prompts.render_explain(title=title, legal_text=legal_text,
                                   verdict=verdict, rationale=rationale,
                                   reference=reference, summary=summary),
        )
        if raw:
            return raw
        return self._fallback_explanation(title, verdict, rationale)

    def generate_art86_request(self, summary: str, conditions: list,
                                overall: dict) -> str:
        """Generate a formal Art. 86 AIA request."""
        cond_lines = "\n".join(
            f"  {i}. {c.get('short', c.get('id', ''))} — {c.get('explanation', '')}"
            for i, c in enumerate(conditions, 1)
        )
        system = (
            "You are a legal assistant helping EU citizens assert their rights under "
            "Article 86 of the EU AI Act (Regulation (EU) 2024/1689). "
            "Write clear, formal, professional legal correspondence. "
            "Do not invent facts; rely only on the information provided."
        )
        verdict_headline = overall.get("headline", "All five conditions are satisfied.")
        user = (
            f"Case summary: {summary}\n\n"
            f"Overall assessment: {verdict_headline}\n\n"
            f"Per-condition analysis:\n{cond_lines}\n\n"
            "Generate a formal REQUEST FOR AN EXPLANATION UNDER ARTICLE 86 AIA "
            "using plain text (no markdown). Structure:\n"
            "1. Opening: who is writing, purpose, cite Art. 86 AIA.\n"
            "2. Section 'BASIS FOR THIS REQUEST': one paragraph per condition "
            "explaining why Art. 86 applies, using the analysis above.\n"
            "3. Section 'FORMAL REQUEST': state explicitly that the person requests "
            "(a) clear and meaningful explanations of the role of the AI system in "
            "the decision-making procedure, and (b) clear and meaningful explanations "
            "of the main elements of the decision taken.\n"
            "4. Closing: polite but firm, note the deployer's legal obligation.\n"
            "End with a signature placeholder line."
        )
        raw = self._chat(system, user)
        if raw:
            return raw
        return self._fallback_art86_request(summary, conditions)

    @staticmethod
    def _fallback_art86_request(summary: str, conditions: list) -> str:
        lines = [
            "REQUEST FOR AN EXPLANATION UNDER ARTICLE 86 OF THE EU AI ACT",
            "",
            "To the deployer of the AI system,",
            "",
            "I am writing to formally request an explanation pursuant to Article 86 "
            "of Regulation (EU) 2024/1689 of the European Parliament and of the "
            'Council (the "EU AI Act") concerning an AI-supported decision that '
            f"significantly affects me. The situation is as follows: {summary}",
            "",
            "BASIS FOR THIS REQUEST — THE FIVE CONDITIONS OF ARTICLE 86(1)",
            "",
            "The following analysis demonstrates that all five cumulative conditions "
            "required under Article 86(1) AIA are satisfied in my case:",
            "",
        ]
        for i, c in enumerate(conditions, 1):
            lines.append(f"{i}. {c.get('short', c.get('id', ''))}")
            lines.append(f"   {c.get('explanation', '')}")
            lines.append("")
        lines += [
            "FORMAL REQUEST",
            "",
            "In light of the foregoing, and pursuant to Article 86(1) of the EU AI "
            "Act, I hereby formally request that you provide me with:",
            "",
            "(a) clear and meaningful explanations of the role of the AI system in "
            "the decision-making procedure leading to the decision that affects me; and",
            "",
            "(b) clear and meaningful explanations of the main elements of the "
            "decision taken.",
            "",
            "I trust you will comply with your legal obligations under the EU AI Act "
            "and look forward to your prompt response.",
            "",
            "Sincerely,",
            "[Your name]",
            "[Date]",
        ]
        return "\n".join(lines)

    @staticmethod
    def _fallback_facts(scenario: str, clarifications: str) -> Dict[str, Any]:
        text = f"{scenario} {clarifications}".lower()

        def has(*words: str) -> bool:
            return any(w in text for w in words)

        annex = ""
        annex_map = {
            "critical_infrastructure": ["electricity", "power grid", "water supply",
                                        "gas supply", "road traffic", "critical infrastructure"],
            "biometrics": ["face", "biometric", "fingerprint", "facial"],
            "education": ["exam", "school", "university", "student", "admission", "grade"],
            "employment": ["job", "hiring", "recruit", "cv", "resume", "promotion", "fired", "employer", "work"],
            "essential_services": ["loan", "credit", "mortgage", "bank", "benefit", "welfare", "insurance"],
            "law_enforcement": ["police", "crime", "offend", "suspect"],
            "migration": ["visa", "asylum", "border", "immigration", "residence permit"],
            "justice_democracy": ["court", "judge", "trial", "election"],
        }
        for key, words in annex_map.items():
            if has(*words):
                annex = key
                break

        decision = has("decision", "rejected", "denied", "refused", "approved",
                       "declined", "accepted", "scored", "flagged", "result")
        adverse = has("rejected", "denied", "refused", "declined", "lost",
                      "unfair", "discriminat", "harm", "wrong", "damage")
        ai = has("ai", "algorithm", "automat", "system", "model", "software")
        hitl = has("clerk", "officer", "employee", "human", "staff", "confirmed",
                   "reviewed", "approved by")
        return {
            "summary": scenario.strip()[:200] or "(no scenario provided)",
            "ai_system_name": "",
            "ai_system_described": ai,
            "decision_described": decision,
            "person_is_subject": has("i ", "my ", "me ", "i'm", "i was", "i were") or True,
            "based_on_ai_output": ai and decision,
            "human_in_the_loop": hitl,
            "deployer_described": has("bank", "employer", "company", "agency",
                                      "authority", "office", "hospital", "school", "police"),
            "deployer_name": "",
            "annex_iii_category": annex,
            "effect_type": "significant" if adverse else ("minor" if decision else "none"),
            "adverse_impact": adverse,
            "impacted_interest": "fundamental rights" if adverse else "",
            "missing_info": [] if (decision and annex) else
                            [x for x, ok in [("which AI system / domain", bool(annex)),
                                             ("what decision was made", decision)] if not ok],
        }

    @staticmethod
    def _fallback_clarify(facts: Dict[str, Any]) -> Dict[str, Any]:
        missing = facts.get("missing_info") or []
        if not missing:
            return {"needs_clarification": False, "questions": []}
        q = []
        if "which AI system / domain" in missing:
            q.append("Which area does this concern (e.g. a loan, a job application, "
                     "an exam, a visa, policing)?")
        if "what decision was made" in missing:
            q.append("What decision or outcome affected you, and who made it?")
        return {"needs_clarification": bool(q), "questions": q[:3]}

    @staticmethod
    def _fallback_explanation(title: str, verdict: str, rationale: str) -> str:
        verb = {"yes": "appears to be met", "no": "does not appear to be met",
                "unclear": "could not be clearly determined"}.get(verdict, verdict)
        return (f"For the condition \"{title}\", this requirement {verb} based on "
                f"the information you gave. Reasoning: {rationale} "
                "(No LLM output — configure an API key for a tailored explanation.)")


_LLM: Optional[LLMClient] = None


def get_llm() -> LLMClient:
    global _LLM
    if _LLM is None:
        _LLM = LLMClient()
    return _LLM
