"""FastAPI backend for Task 1: Customer Support Agent with Ticketing & Dashboard."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import load_root_env
from shared.ollama_client import OllamaClient

from .agent import SupportAgent, load_policies
from .db import SupportDatabase

load_root_env()

APP_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = APP_DIR.parent / "frontend"
BRAND_NAME = os.getenv("TASK1_BRAND_NAME", "NovaCart")
DB_PATH = Path(os.getenv("TASK1_DB_PATH", str(APP_DIR.parent / "data" / "support.db")))
if not DB_PATH.is_absolute():
    DB_PATH = REPO_ROOT / DB_PATH

db = SupportDatabase(DB_PATH)
db.seed_demo_data()
ollama = OllamaClient()
agent = SupportAgent(db, brand_name=BRAND_NAME, ollama=ollama)

app = FastAPI(title=f"{BRAND_NAME} Support Agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class TicketPatchRequest(BaseModel):
    status: str | None = None
    priority: str | None = None
    note: str | None = None


@app.get("/api/health")
def health() -> dict[str, Any]:
    online = ollama.is_available(timeout=1.5)
    return {
        "status": "ok",
        "brand": BRAND_NAME,
        "ollama_online": online,
        "ollama_model": ollama.model,
        "ollama_url": ollama.base_url,
        "stats": db.get_stats(),
    }


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    return agent.handle_message(req.session_id, req.message)


@app.get("/api/chat/{session_id}/history")
def chat_history(session_id: str) -> dict[str, Any]:
    return {"session_id": session_id, "messages": db.get_history(session_id, limit=50)}


@app.delete("/api/chat/{session_id}")
def reset_chat(session_id: str) -> dict[str, str]:
    db.clear_session(session_id)
    return {"status": "cleared", "session_id": session_id}


@app.get("/api/tickets")
def list_tickets() -> dict[str, Any]:
    return {"tickets": db.list_tickets(), "stats": db.get_stats()}


@app.get("/api/tickets/{ticket_id}")
def get_ticket(ticket_id: str) -> dict[str, Any]:
    found = db.get_ticket(ticket_id)
    if not found:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return found


@app.patch("/api/tickets/{ticket_id}")
def patch_ticket(ticket_id: str, body: TicketPatchRequest) -> dict[str, Any]:
    updated = db.update_ticket(
        ticket_id,
        status=body.status,
        priority=body.priority,
        note=body.note,
        author="human_agent",
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return updated


@app.get("/api/escalations")
def list_escalations() -> dict[str, Any]:
    return {"escalations": db.list_escalations(), "stats": db.get_stats()}


@app.post("/api/escalations/{escalation_id}/resolve")
def resolve_escalation(escalation_id: str) -> dict[str, Any]:
    updated = db.resolve_escalation(escalation_id)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Escalation {escalation_id} not found")
    return updated


@app.get("/api/policies")
def get_policies() -> dict[str, str]:
    return {"brand": BRAND_NAME, "policies": load_policies()}


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend not built yet")
    return FileResponse(index_file)
