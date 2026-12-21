# Task 1: Customer Support Agent with Ticketing

AI support agent for **NovaCart** (configurable via `TASK1_BRAND_NAME` in `.env`) that converses naturally, asks clarifying questions, creates/updates tickets via tool calls, stays grounded in store policies, and escalates to a human with a crisp summary when necessary.

## Planned Architecture
- `app/policies.md` — Ground-truth store policies (shipping, refunds, warranty, account resets, escalation rules).
- `app/db.py` — SQLite schema & CRUD (`tickets`, `ticket_notes`, `conversations`, `escalations`).
- `app/tools.py` — Tool definitions & handlers (`create_ticket`, `get_ticket`, `update_ticket`, `escalate`).
- `app/agent.py` — Provider-agnostic LLM tool-calling loop (Gemini / OpenAI / deterministic mock mode).
- `app/main.py` — FastAPI server serving chat API, ticket dashboard API, and static web UI.
- `frontend/` — Customer chat UI (with optional Web Speech voice input/output) + support tickets & escalation dashboard.

## Setup
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```
