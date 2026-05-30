from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config
from .assessment import assess_scenario, _annex_list_str
from .knowledge_graph import get_kg
from .llm import get_llm
from .ontology import ANNEX_III

app = FastAPI(title="Clarity86 - AI Act Article 86 assistant", version="1.0")


class JurisdictionReq(BaseModel):
    located_in_eu: bool
    decision_used_in_eu: bool


class ClarifyReq(BaseModel):
    scenario: str
    clarifications: Optional[str] = ""


class AssessReq(BaseModel):
    scenario: str
    clarifications: Optional[str] = ""


class GenerateRequestReq(BaseModel):
    summary: str
    conditions: List[Dict[str, Any]]
    overall: Dict[str, Any]


@app.post("/api/jurisdiction")
def jurisdiction(req: JurisdictionReq):
    applicable = req.located_in_eu or req.decision_used_in_eu
    if applicable:
        return {"applicable": True,
                "message": "Your situation is within the territorial scope of the "
                           "AI Act. Let's look at your case."}
    return {"applicable": False,
            "message": "Because you are not located in the EU and the decision "
                       "was not taken or used in the EU, Article 86 of the AI Act "
                       "does not apply to your case."}


@app.post("/api/clarify")
def clarify(req: ClarifyReq):
    llm = get_llm()
    facts = llm.extract_facts(req.scenario, req.clarifications or "",
                              _annex_list_str())
    result = llm.clarify(req.scenario, facts)
    return {"needs_clarification": bool(result.get("needs_clarification")),
            "questions": result.get("questions", []),
            "facts": facts}


@app.post("/api/assess")
def assess(req: AssessReq):
    return assess_scenario(req.scenario, req.clarifications or "")


@app.post("/api/generate-request")
def generate_request(req: GenerateRequestReq):
    llm = get_llm()
    text = llm.generate_art86_request(req.summary, req.conditions, req.overall)
    return {"text": text}


@app.get("/api/kg/stats")
def kg_stats():
    kg = get_kg()
    return {"stats": kg.stats(),
            "annex_iii": [{"point": c.point, "title": c.title,
                           "excluded": c.excluded_by_art86} for c in ANNEX_III],
            "llm_enabled": get_llm().enabled,
            "model": config.OPENAI_MODEL}


def _ensure_reference_placeholders() -> None:
    refs_dir = config.FRONTEND_DIR / "assets" / "refs"
    refs_dir.mkdir(parents=True, exist_ok=True)
    labels = {
        "ref_c1": "SCHUFA C-634/21\nExistence of a\n'decision'",
        "ref_c2": "Art. 86(1)\nBased on the\nAI output",
        "ref_c3": "Art. 49 / 71 DB\nSystem within\nscope",
        "ref_c4": "SCHUFA C-634/21\nLegal / significant\neffect",
        "ref_c5": "Recital 29 + Charter\nAdverse impact\non rights",
    }
    for ref_id, label in labels.items():
        path = refs_dir / f"{ref_id}.svg"
        if path.exists():
            continue
        lines = label.split("\n")
        tspans = "".join(
            f'<tspan x="200" dy="{0 if i == 0 else 34}">{ln}</tspan>'
            for i, ln in enumerate(lines))
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="240" viewBox="0 0 400 240">
  <rect width="400" height="240" rx="12" fill="#0f2a4a"/>
  <rect x="10" y="10" width="380" height="220" rx="8" fill="none" stroke="#3b82f6" stroke-dasharray="6 6"/>
  <text x="200" y="70" fill="#cbd5e1" font-family="Segoe UI, sans-serif" font-size="13" text-anchor="middle" letter-spacing="1">DUMMY LEGAL PRINT</text>
  <text x="200" y="120" fill="#f8fafc" font-family="Segoe UI, sans-serif" font-size="22" font-weight="600" text-anchor="middle">{tspans}</text>
</svg>"""
        path.write_text(svg, encoding="utf-8")


_ensure_reference_placeholders()


app.mount("/assets", StaticFiles(directory=str(config.FRONTEND_DIR / "assets")),
          name="assets")


@app.get("/")
def index():
    return FileResponse(str(config.FRONTEND_DIR / "index.html"))


@app.get("/app.js")
def appjs():
    return FileResponse(str(config.FRONTEND_DIR / "app.js"))


@app.get("/styles.css")
def styles():
    return FileResponse(str(config.FRONTEND_DIR / "styles.css"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host=config.HOST, port=config.PORT, reload=True)
