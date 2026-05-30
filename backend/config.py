from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
KG_DIR = ROOT_DIR / "kg"
FRONTEND_DIR = ROOT_DIR / "frontend"

AI_ACT_XML = DATA_DIR / "aiAct.xml"
CHARTER_HTML = DATA_DIR / "CharterofFundamentalRightsEU.html"
ART49_DB = DATA_DIR / "art49_database.txt"
ONTOLOGY_TTL = KG_DIR / "ai_act_art86.ttl"

load_dotenv(ROOT_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.2").strip()

LLM_ENABLED = bool(OPENAI_API_KEY)

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
