"""Google ADK Dev UI entrypoint exposing `root_agent` for `adk web`."""

import sys
from pathlib import Path

# Ensure `backend/` is on sys.path and `.env` is loaded from `backend/.env`
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv

load_dotenv(BACKEND_DIR / ".env")

from app.agents.data_agent import _build_orchestrator_agent

root_agent = _build_orchestrator_agent()
