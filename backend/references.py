from __future__ import annotations

from typing import Dict

REFERENCES: Dict[str, Dict[str, str]] = {
    "ref_c1": {
        "title": "C1 - Existence of a 'decision'",
        "source": "CJEU, SCHUFA, C-634/21",
        "citation": "Any affected person subject to a decision ...",
        "snippet": ("The reference is to SCHUFA (C-634/21) and its interpretation "
                    "of the concept of \"decision\" in the context of Art. 22 GDPR, "
                    "thus implying an \"opinion\" or \"position\" with a "
                    "\"binding character\"."),
        "image": "/assets/refs/ref_c1.svg",
    },
    "ref_c2": {
        "title": "C2 - Decision based on the AI system's output",
        "source": "Regulation (EU) 2024/1689, Art. 86(1)",
        "citation": ("... taken by the deployer on the basis of the output from a "
                     "high-risk AI system ..."),
        "snippet": ("\"Based on output\" includes not only decisions \"based solely "
                    "on automated processing\", but also cases in which "
                    "human-in-the-loop guarantees are present."),
        "image": "/assets/refs/ref_c2.svg",
    },
    "ref_c3": {
        "title": "C3 - System within scope (Article 49 database search)",
        "source": "Regulation (EU) 2024/1689, Art. 49 & Art. 71; Annex III; Art. 6(3)",
        "citation": ("... a high-risk AI system listed in Annex III, with the "
                     "exception of systems listed under point 2 thereof ..."),
        "snippet": ("The search is operated within the database under Art. 49 and "
                    "Art. 71 of the AI Act, which includes only systems listed in "
                    "Annex III, with the exclusion of point 2, and the exclusion of "
                    "systems under Art. 6(3). These are the only systems falling "
                    "under the scope of Art. 86."),
        "image": "/assets/refs/ref_c3.svg",
    },
    "ref_c4": {
        "title": "C4 - Legal or similarly significant effects",
        "source": "CJEU, SCHUFA, C-634/21",
        "citation": ("... which produces legal effects or similarly significantly "
                     "affects that person ..."),
        "snippet": ("The reference is to SCHUFA (C-634/21), describing \"similarly "
                    "significant\" as encompassing socio-economic harms that "
                    "materially affect an individual's autonomy and economic "
                    "freedom."),
        "image": "/assets/refs/ref_c4.svg",
    },
    "ref_c5": {
        "title": "C5 - Adverse impact on health, safety or fundamental rights",
        "source": "Regulation (EU) 2024/1689, Recital 29; Charter of Fundamental Rights (2012/C 326/02)",
        "citation": ("... in a way that they consider to have an adverse impact on "
                     "their health, safety or fundamental rights ..."),
        "snippet": ("The reference for \"adverse impact\" is to Recital 29, which "
                    "suggests it includes harms to health or financial interests "
                    "resulting from AI systems that materially distort behaviour "
                    "and undermine autonomy and decision-making. The assessment of "
                    "the existence of an adverse impact ultimately lies with the "
                    "affected person. The fundamental rights taken into "
                    "consideration are those in the Charter of Fundamental Rights "
                    "of the European Union."),
        "image": "/assets/refs/ref_c5.svg",
    },
}


def get_reference(ref_id: str) -> Dict[str, str]:
    return REFERENCES.get(ref_id, {
        "title": "Reference unavailable",
        "source": "",
        "citation": "",
        "snippet": "",
        "image": "",
    })
