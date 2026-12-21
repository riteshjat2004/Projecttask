# Task 1: Customer Support Agent with Ticketing

End-to-end AI support agent prototype for **NovaCart** powered by **local Ollama (`llama3.2:3b`)** with native tool calling, deterministic policy guardrails, voice input/output (Web Speech API), and a live tickets & escalation dashboard.

## Features
- **Multi-turn chat agent** grounded in [`app/policies.md`](app/policies.md) (no hallucinated refunds or policies).
- **Clean tool calling:** `create_ticket`, `get_ticket`, `update_ticket`, and `escalate` (with collapsible live tool-call traces in the UI).
- **Human handoff guardrails:** Automatically escalates explicit human requests, frustration/legal threats, fraud/locked accounts, and refunds > ₹5,000 ($60) with a concise handoff summary.
- **Offline fallback mode:** If Ollama isn't running, the prototype automatically switches to deterministic tool-calling mode so every flow remains testable immediately.
- **Voice bonus:** Microphone voice input and optional spoken replies via browser Web Speech API.
- **Dashboard:** Live KPI cards, escalation queue with handoff summaries & resolution button, and ticket management with status updates and notes.

## Run Locally
1. (Recommended) Start Ollama (`ollama serve` or launch the Ollama desktop app). Model used: `llama3.2:3b`.
2. Start the server from `d:\Projecttask\task1-support-agent`:
   ```bash
   uvicorn app.main:app --reload --port 8001
   ```
3. Open `http://localhost:8001` in your browser.
