from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

ART86_EID = "chp_IX__sec_4__art_86"
ART86_PARA1 = (
    "Any affected person subject to a decision which is taken by the deployer on "
    "the basis of the output from a high-risk AI system listed in Annex III, with "
    "the exception of systems listed under point 2 thereof, and which produces "
    "legal effects or similarly significantly affects that person in a way that "
    "they consider to have an adverse impact on their health, safety or "
    "fundamental rights shall have the right to obtain from the deployer clear and "
    "meaningful explanations of the role of the AI system in the decision-making "
    "procedure and the main elements of the decision taken."
)


@dataclass(frozen=True)
class AnnexIIICategory:

    point: int
    key: str
    title: str
    excluded_by_art86: bool = False
    examples: List[str] = field(default_factory=list)


ANNEX_III: List[AnnexIIICategory] = [
    AnnexIIICategory(
        1, "biometrics", "Biometrics",
        examples=["remote biometric identification", "biometric categorisation",
                  "emotion recognition"],
    ),
    AnnexIIICategory(
        2, "critical_infrastructure", "Critical infrastructure",
        excluded_by_art86=True,
        examples=["safety of road traffic", "supply of water, gas, electricity"],
    ),
    AnnexIIICategory(
        3, "education", "Education and vocational training",
        examples=["admission to education", "evaluating learning outcomes",
                  "detecting prohibited behaviour during tests"],
    ),
    AnnexIIICategory(
        4, "employment", "Employment, workers management and self-employment",
        examples=["recruitment", "filtering applications", "promotion decisions",
                  "task allocation", "termination of contracts"],
    ),
    AnnexIIICategory(
        5, "essential_services",
        "Access to essential private and public services and benefits",
        examples=["creditworthiness / credit scoring", "social security benefits",
                  "emergency services dispatch", "health and life insurance pricing"],
    ),
    AnnexIIICategory(
        6, "law_enforcement", "Law enforcement",
        examples=["risk of offending or re-offending", "polygraphs",
                  "evaluating reliability of evidence", "profiling"],
    ),
    AnnexIIICategory(
        7, "migration", "Migration, asylum and border control management",
        examples=["visa and asylum applications", "risk assessment of migrants",
                  "verification of travel documents"],
    ),
    AnnexIIICategory(
        8, "justice_democracy", "Administration of justice and democratic processes",
        examples=["assisting a judicial authority", "influencing elections"],
    ),
]

ANNEX_III_BY_KEY: Dict[str, AnnexIIICategory] = {c.key: c for c in ANNEX_III}


@dataclass(frozen=True)
class Condition:

    id: str
    short: str
    title: str
    legal_text: str
    reference_id: str
    fact_key: str
    icon: str


CONDITIONS: List[Condition] = [
    Condition(
        id="c1",
        short="A 'decision' exists",
        title="There is a 'decision' affecting you",
        legal_text="Any affected person subject to a decision",
        reference_id="ref_c1",
        fact_key="decision_exists",
        icon="\U0001F4DD",  # memo
    ),
    Condition(
        id="c2",
        short="Based on AI output",
        title="The decision is based on the output of the AI system",
        legal_text=("which is taken by the deployer on the basis of the output "
                    "from a high-risk AI system"),
        reference_id="ref_c2",
        fact_key="based_on_ai_output",
        icon="\U0001F916",  # robot
    ),
    Condition(
        id="c3",
        short="System in scope (Art. 49 DB)",
        title="The system is within scope (Article 49 database search)",
        legal_text=("a high-risk AI system listed in Annex III, with the exception "
                    "of systems listed under point 2 thereof"),
        reference_id="ref_c3",
        fact_key="in_scope_art49",
        icon="\U0001F6E2",  # database
    ),
    Condition(
        id="c4",
        short="Legal or significant effect",
        title="It produces legal effects or similarly significantly affects you",
        legal_text=("which produces legal effects or similarly significantly "
                    "affects that person"),
        reference_id="ref_c4",
        fact_key="legal_or_significant_effect",
        icon="⚖️",  # balance scale
    ),
    Condition(
        id="c5",
        short="Adverse impact on rights",
        title="With an adverse impact on your health, safety or fundamental rights",
        legal_text=("in a way that they consider to have an adverse impact on "
                    "their health, safety or fundamental rights"),
        reference_id="ref_c5",
        fact_key="adverse_impact_rights",
        icon="\U0001F6E1️",  # shield
    ),
]

CONDITIONS_BY_ID: Dict[str, Condition] = {c.id: c for c in CONDITIONS}
