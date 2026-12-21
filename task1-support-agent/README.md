# Task 1: Customer Support Agent with Ticketing

End-to-end AI customer support prototype for **NovaCart** (configurable via `TASK1_BRAND_NAME` in `.env`). The agent converses naturally, answers strictly from documented store policies, calls structured tools to create/lookup/update tickets, and escalates to a human specialist with a full handoff summary when needed.

## What Was Built

### Core Capabilities
- **Policy-grounded multi-turn chat** strictly scoped to [`app/policies.md`](app/policies.md) (shipping, 30-day returns, ₹5,000 autonomous refund cap, 30-minute password reset expiry, security rules).
- **Structured LLM tool calling** ([`app/tools.py`](app/tools.py)) executed against SQLite:
  - `create_ticket` — opens a ticket with `title`, `description`, `category`, `priority`, `status`, optional `customer_email` / `order_id`
  - `get_ticket` — finds tickets by `ticket_id`, `customer_email`, or `order_id`
  - `update_ticket` — appends customer notes or updates `status` / `priority`
  - `escalate` — creates a `pending_human` escalation with reason, sentiment, priority, and context summary, and marks the linked ticket `escalated`
- **Deterministic safety & escalation guardrails** ([`app/agent.py`](app/agent.py)) layered ahead of the local 3B model so critical handoffs never slip through:
  - Explicit requests for a human / manager / live agent
  - Strong frustration, legal threats, or chargeback mentions
  - Suspected fraud, unauthorized charges, or locked accounts
  - Refund requests exceeding **₹5,000** (or **\$60**)
- **Dual execution mode:** Uses local **Ollama (`llama3.2:3b`)** when available; automatically falls back to deterministic tool-calling logic when Ollama is offline so every reviewer flow works immediately.

### Bonuses Included
- **Voice input & output** using browser Web Speech API (`SpeechRecognition` mic button + optional spoken replies toggle).
- **Live Tickets & Escalations Dashboard** with KPI cards, status dropdown updates, note history, escalation queue with handoff summaries, and **Mark Handled by Human** action.
- **Collapsible tool-call inspector** under assistant messages showing exact JSON tool arguments and responses.
- **Starter demo tickets** seeded automatically on first boot (`NC-1042A1`, `NC-2089B4`).

## Project Structure

```text
task1-support-agent/
├── app/
│   ├── __init__.py
│   ├── agent.py         # Ollama tool-calling loop, guardrails, offline fallback
│   ├── db.py            # SQLite schema, CRUD, history, stats, demo seeding
│   ├── main.py          # FastAPI server & REST API
│   ├── policies.md      # Ground-truth store policy document
│   └── tools.py         # JSON tool schemas (create/get/update/escalate)
├── frontend/
│   ├── index.html       # Customer chat, dashboard & policies tabs
│   ├── styles.css       # Dark responsive UI styling
│   └── app.js           # Chat client, tool trace toggle, voice I/O, dashboard
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Serves the web UI |
| `GET` | `/api/health` | Status, Ollama availability, active model, ticket KPIs |
| `POST` | `/api/chat` | Processes a user turn (`session_id`, `message`) and returns reply + `tool_calls` |
| `GET` | `/api/chat/{session_id}/history` | Retrieves persisted conversation history |
| `DELETE` | `/api/chat/{session_id}` | Clears a conversation session |
| `GET` | `/api/tickets` | Lists all tickets with notes and aggregate stats |
| `GET` | `/api/tickets/{ticket_id}` | Fetches a single ticket and its notes |
| `PATCH` | `/api/tickets/{ticket_id}` | Updates ticket status, priority, or appends a human note |
| `GET` | `/api/escalations` | Lists human handoff escalations and stats |
| `POST` | `/api/escalations/{escalation_id}/resolve` | Marks an escalation handled and moves ticket to `in_progress` |
| `GET` | `/api/policies` | Returns the raw `policies.md` ground truth |

## Database Schema (SQLite)

Stored at `data/support.db` (override via `TASK1_DB_PATH`):
- `tickets` — ticket metadata, category/priority/status `CHECK` constraints, timestamps
- `ticket_notes` — timestamped audit trail linked by foreign key to `tickets`
- `escalations` — handoff reason, sentiment, summary, priority, `pending_human`/`resolved` state
- `conversations` — persisted per-session message history + serialized `tool_calls_json`

## Setup & Run

```powershell
cd task1-support-agent
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```
Open `http://127.0.0.1:8001` (if port `8001` is busy, run with `--port 8011`).

## Quick Demo Flows
1. **Policy Q&A:** *"How long does a password reset link last?"* → answers `30 minutes` without opening a ticket.
2. **Create Ticket:** *"My order ORD-9912 arrived damaged and I paid ₹1,800. My email is rohan@example.com"* → calls `create_ticket`.
3. **Check Returning Ticket:** *"What's happening with my ticket NC-1042A1?"* → calls `get_ticket`.
4. **Update Ticket:** *"Please add a note to NC-1042A1: still no courier SMS."* → calls `update_ticket`.
5. **Escalate:** *"I want a refund of ₹12,000 for my defective laptop!"* or *"I want to speak to a human manager."* → triggers `escalate` with handoff summary and updates **Tickets & Escalations**.

## Verification

Verified end-to-end with FastAPI `TestClient` against an isolated temporary SQLite database—**all 8 flows passed** (UI serving, health/demo seed, policy Q&A, ticket creation, returning lookup, note update, ₹12,000 refund guardrail escalation + resolve, and explicit human-manager escalation).
