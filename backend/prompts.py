from __future__ import annotations

from typing import Dict


_TASK_FOOTER = (
    "\n\nUser scenario:\n\"\"\"{scenario}\"\"\"\n"
    "Clarifications provided:\n\"\"\"{clarifications}\"\"\"\n"
    "Knowledge-graph / symbolic context:\n{kg_context}\n\n"
    "Decide whether THIS condition is satisfied for the citizen. Respond with a "
    "STRICT JSON object only: "
    '{{"verdict": "yes|no|unclear", "confidence": 0.0-1.0, "rationale": "..."}}.'
)

# C1 - existence of a "decision".
_C1 = (
    "You assess Article 86(1) of the EU AI Act. Verify the existence of a "
    "\"decision\". A \"decision\" implies an \"opinion\" or \"position\" with a "
    "\"binding character\" towards the affected person (drawing on the CJEU "
    "interpretation in SCHUFA, C-634/21, of the notion of \"decision\" under "
    "Article 22 GDPR). A mere informational output with no binding consequence is "
    "not a \"decision\"."
    + _TASK_FOOTER
)

# C2 - the decision is based on the output of the AI system.
_C2 = (
    "You assess Article 86(1) of the EU AI Act. Verify that the decision is "
    "based on the output of the AI system. \"Based on the output\" is broad: it "
    "covers not only decisions \"based solely on automated processing\", but also "
    "cases where human-in-the-loop safeguards are present, i.e. where a human "
    "formally takes the decision but relies on the AI system's output."
    + _TASK_FOOTER
)

# C3 - the system is within the scope of Article 86 (Article 49 database search).
_C3 = (
    "You assess Article 86(1) of the EU AI Act. Verify whether the AI system "
    "falls within the scope of the Article by checking the registration database "
    "provided for in Article 49 (and Article 71) of the AI Act. That database "
    "contains only high-risk systems listed in Annex III, EXCLUDING point 2 "
    "(critical infrastructure), and EXCLUDING systems exempted under Article 6(3). "
    "Only systems falling within this scope are covered by Article 86. Use the "
    "registry entries and Annex III mapping in the context below."
    + _TASK_FOOTER
)

# C4 - legal effects or similarly significant effects.
_C4 = (
    "You assess Article 86(1) of the EU AI Act. Assess whether the decision "
    "produces \"legal effects\" or \"similarly significantly affects\" the "
    "affected person. Interpret \"similarly significant\" (following SCHUFA, "
    "C-634/21) as encompassing socio-economic harms that materially affect an "
    "individual's autonomy and economic freedom."
    + _TASK_FOOTER
)

# C5 - adverse impact on health, safety or fundamental rights.
_C5 = (
    "You assess Article 86(1) of the EU AI Act. Guide the person in assessing "
    "whether they consider the decision to have an \"adverse impact\" on their "
    "health, safety or fundamental rights, and SUGGEST which fundamental rights "
    "may be affected given their situation. \"Adverse impact\" (Recital 29) "
    "includes harms to health or financial interests resulting from AI systems "
    "that materially distort behaviour and undermine autonomy and decision-making. "
    "The ultimate assessment of whether an adverse impact exists lies with the "
    "affected person. The fundamental rights to consider are those in the Charter "
    "of Fundamental Rights of the European Union (see the candidate rights in the "
    "context below). In the rationale, name the most relevant Charter right(s)."
    + _TASK_FOOTER
)

CONDITION_PROMPTS: Dict[str, str] = {
    "c1": _C1,
    "c2": _C2,
    "c3": _C3,
    "c4": _C4,
    "c5": _C5,
}


def render_condition_prompt(cid: str, *, legal_text: str, scenario: str,
                            clarifications: str, kg_context: str) -> str:
    template = CONDITION_PROMPTS.get(cid, _C1)
    return template.format(cid=cid, legal_text=legal_text, scenario=scenario,
                           clarifications=clarifications or "(none)",
                           kg_context=kg_context or "(none)")


EXTRACTION_SYSTEM = (
    "You are a legal-tech information extractor for EU AI Act Article 86. "
    "From a citizen's plain-language scenario, extract structured facts. "
    "Be conservative: only assert a fact you can support from the text. "
    "Return STRICT JSON only, no prose."
)

EXTRACTION_USER = """Scenario from the citizen:
\"\"\"{scenario}\"\"\"

Clarifying answers already provided (may be empty):
\"\"\"{clarifications}\"\"\"

Annex III high-risk categories (key -> title):
{annex_list}

Extract this exact JSON schema:
{{
  "summary": "one-sentence neutral summary of the situation",
  "ai_system_name": "name of the AI system/tool if stated, else ''",
  "ai_system_described": true/false,           // is an AI/automated system involved at all?
  "decision_described": true/false,            // is there a concrete, binding decision/outcome about the person?
  "person_is_subject": true/false,             // is the citizen the one affected by the decision?
  "based_on_ai_output": true/false,            // is the decision based on the AI system's output (even with a human in the loop)?
  "human_in_the_loop": true/false,             // did a human formally take/confirm the decision using the AI output?
  "deployer_described": true/false,            // is an organisation using the system to decide?
  "deployer_name": "organisation that took the decision if stated, else ''",
  "annex_iii_category": "one key from the list above, or '' if none fits",
  "effect_type": "legal | significant | minor | none",
  "adverse_impact": true/false,                // does the person see a negative impact?
  "impacted_interest": "free text: which health/safety/right is affected",
  "missing_info": ["short labels of the most important facts still missing"]
}}"""


def render_extraction(scenario: str, clarifications: str, annex_list: str) -> str:
    return EXTRACTION_USER.format(scenario=scenario,
                                  clarifications=clarifications or "(none)",
                                  annex_list=annex_list)


CLARIFY_SYSTEM = (
    "You help a citizen describe their situation well enough to assess AI Act "
    "Article 86. Ask only for genuinely decision-relevant missing facts, at most "
    "three short questions, in plain language. **Do not ask any question if not strictly needed.**"
    "Return STRICT JSON only."
)

CLARIFY_USER = """The citizen wrote:
\"\"\"{scenario}\"\"\"

Structured facts extracted so far:
{facts}

If the scenario is already informative enough to assess all five Article 86
conditions, return {{"needs_clarification": false, "questions": []}}.
Otherwise return {{"needs_clarification": true, "questions": ["...", "..."]}}
with up to three plain-language questions targeting the missing facts."""


def render_clarify(scenario: str, facts_json: str) -> str:
    return CLARIFY_USER.format(scenario=scenario, facts=facts_json)


EXPLAIN_SYSTEM = (
    "You explain a single EU AI Act Article 86 condition to a non-lawyer "
    "citizen. Be concise and non-technical. 1-2 short sentences. "
    "Explain WHY the condition was judged the way it was, referring to the "
    "citizen's own situation. Do not give legal advice or guarantees."
)

EXPLAIN_USER = """Condition: {title}
Legal basis (Article 86(1)): "{legal_text}"
Verdict for this citizen: {verdict}
Assessment rationale: {rationale}
Knowledge-graph reference: {reference}
Citizen's situation: {summary}

Write the explanation now."""


def render_explain(*, title: str, legal_text: str, verdict: str, rationale: str,
                   reference: str, summary: str) -> str:
    return EXPLAIN_USER.format(title=title, legal_text=legal_text,
                               verdict=verdict, rationale=rationale,
                               reference=reference, summary=summary)
