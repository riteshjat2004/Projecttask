"""Customer support agent powered by local Ollama (tool calling) with deterministic policy guardrails."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

# Ensure repo root is importable when running inside task1-support-agent/
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.ollama_client import OllamaClient, OllamaError

from .db import SupportDatabase
from .tools import TOOL_SCHEMAS

POLICIES_PATH = Path(__file__).resolve().parent / "policies.md"

TICKET_ID_RE = re.compile(r"\b(NC-[A-Z0-9]{4,8})\b", re.IGNORECASE)
ORDER_ID_RE = re.compile(r"\b(ORD-[A-Z0-9]{3,10})\b", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
AMOUNT_RE = re.compile(r"(?:₹|rs\.?|inr|\$)\s*(\d[\d,]*)", re.IGNORECASE)

HUMAN_REQUEST_RE = re.compile(
    r"\b(human|real person|live agent|manager|supervisor|speak to someone|talk to a person|escalate)\b",
    re.IGNORECASE,
)
FRUSTRATION_RE = re.compile(
    r"\b(ridiculous|terrible|worst|pathetic|scam|useless|furious|angry|fed up|unacceptable|horrible|cheated|lawsuit|lawyer|chargeback|consumer court)\b",
    re.IGNORECASE,
)
FRAUD_RE = re.compile(
    r"\b(fraud|hacked|unauthorized|stolen card|account compromised|locked out)\b",
    re.IGNORECASE,
)
VALID_CATEGORIES = {"order", "refund", "account", "technical", "billing", "general"}
VALID_PRIORITIES = {"low", "medium", "high", "urgent"}
VALID_STATUSES = {"open", "in_progress", "waiting_customer", "escalated", "resolved", "closed"}
VALID_SENTIMENTS = {"calm", "neutral", "frustrated", "angry"}


def load_policies() -> str:
    return POLICIES_PATH.read_text(encoding="utf-8") if POLICIES_PATH.exists() else ""


def build_system_prompt(brand_name: str = "NovaCart") -> str:
    policies = load_policies()
    return f"""You are a helpful, calm, concise customer support agent for {brand_name}.

STRICT RULES:
- Only state policies written in the store policies below. Never invent exceptions, discounts, or promises.
- Ask short clarifying questions before opening a ticket if you don't yet know the issue details (like order ID, email, or what went wrong).
- Use `create_ticket` when the user reports a concrete issue and you have enough detail to log it.
- Use `get_ticket` whenever a returning customer asks about an existing ticket, gives a ticket ID (e.g. NC-1042A1), email, or order ID.
- Use `update_ticket` to add notes or update status/priority when a customer shares new info on an existing ticket.
- Use `escalate` immediately if the customer asks for a human/manager, is frustrated/angry, mentions fraud/legal/chargeback, or wants a refund above ₹5,000. Always include a concise handoff summary.
- Keep responses warm, clear, and concise (2–4 sentences unless listing ticket details).
- Never ask for passwords, OTPs, CVVs, or full card numbers.

STORE POLICIES:
{policies}
"""


def _detect_guardrail_trigger(user_message: str) -> dict[str, Any] | None:
    """Deterministic safety check so critical escalations never slip past a small local LLM."""
    if FRAUD_RE.search(user_message):
        return {
            "reason": "Suspected fraud, unauthorized activity, or locked account",
            "sentiment": "frustrated",
            "priority": "urgent",
            "category": "account",
        }
    if HUMAN_REQUEST_RE.search(user_message):
        return {
            "reason": "Customer explicitly requested a human agent",
            "sentiment": "frustrated" if FRUSTRATION_RE.search(user_message) else "neutral",
            "priority": "high",
            "category": "general",
        }
    if FRUSTRATION_RE.search(user_message):
        return {
            "reason": "High customer frustration or legal/chargeback escalation risk",
            "sentiment": "angry",
            "priority": "urgent",
            "category": "general",
        }
    for match in AMOUNT_RE.finditer(user_message):
        raw_amount = match.group(1).replace(",", "")
        try:
            amount = int(raw_amount)
        except ValueError:
            continue
        if "refund" in user_message.lower() and (
            ("$" in match.group(0) and amount > 60) or ("$" not in match.group(0) and amount > 5000)
        ):
            return {
                "reason": f"Refund request exceeds autonomous approval limit ({match.group(0)})",
                "sentiment": "neutral",
                "priority": "high",
                "category": "refund",
            }
    return None


def _parse_args(raw_args: Any) -> dict[str, Any]:
    if isinstance(raw_args, dict):
        return raw_args
    if isinstance(raw_args, str):
        try:
            parsed = json.loads(raw_args)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


class SupportAgent:
    def __init__(
        self,
        db: SupportDatabase,
        *,
        brand_name: str = "NovaCart",
        ollama: OllamaClient | None = None,
    ) -> None:
        self.db = db
        self.brand_name = brand_name
        self.ollama = ollama or OllamaClient()

    def execute_tool(self, session_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "create_ticket":
            category = str(args.get("category", "general")).lower()
            priority = str(args.get("priority", "medium")).lower()
            ticket = self.db.create_ticket(
                {
                    "title": str(args.get("title") or "Customer support request")[:120],
                    "description": str(args.get("description") or "No description provided."),
                    "category": category if category in VALID_CATEGORIES else "general",
                    "priority": priority if priority in VALID_PRIORITIES else "medium",
                    "customer_email": args.get("customer_email"),
                    "customer_name": args.get("customer_name"),
                    "order_id": args.get("order_id"),
                }
            )
            return {"ok": True, "ticket": ticket}

        if name == "get_ticket":
            ticket_id = args.get("ticket_id")
            if ticket_id:
                found = self.db.get_ticket(str(ticket_id))
                if found:
                    return {"ok": True, "tickets": [found]}
                return {"ok": False, "error": f"No ticket found with ID {ticket_id}."}
            matches = self.db.find_tickets(
                customer_email=args.get("customer_email"),
                order_id=args.get("order_id"),
            )
            if matches:
                return {"ok": True, "tickets": matches}
            return {"ok": False, "error": "No matching tickets found."}

        if name == "update_ticket":
            ticket_id = str(args.get("ticket_id") or "")
            if not ticket_id:
                return {"ok": False, "error": "ticket_id is required."}
            status = str(args["status"]).lower() if args.get("status") else None
            priority = str(args["priority"]).lower() if args.get("priority") else None
            updated = self.db.update_ticket(
                ticket_id,
                status=status if status in VALID_STATUSES else None,
                priority=priority if priority in VALID_PRIORITIES else None,
                note=str(args["note"]) if args.get("note") else None,
                author="customer_via_ai",
            )
            if not updated:
                return {"ok": False, "error": f"Ticket {ticket_id} not found."}
            return {"ok": True, "ticket": updated}

        if name == "escalate":
            sentiment = str(args.get("sentiment", "neutral")).lower()
            priority = str(args.get("priority", "high")).lower()
            ticket_id = args.get("ticket_id")
            if ticket_id and not self.db.get_ticket(str(ticket_id)):
                ticket_id = None
            esc = self.db.create_escalation(
                {
                    "ticket_id": ticket_id,
                    "session_id": session_id,
                    "reason": str(args.get("reason") or "Escalated for human review"),
                    "sentiment": sentiment if sentiment in VALID_SENTIMENTS else "neutral",
                    "priority": priority if priority in VALID_PRIORITIES else "high",
                    "summary": str(args.get("summary") or "Customer requires specialist assistance."),
                }
            )
            return {"ok": True, "escalation": esc}

        return {"ok": False, "error": f"Unknown tool: {name}"}

    def _run_ollama_turn(self, session_id: str, history: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
        messages: list[dict[str, Any]] = [{"role": "system", "content": build_system_prompt(self.brand_name)}]
        for item in history:
            if item["role"] in {"user", "assistant"}:
                messages.append({"role": item["role"], "content": item["content"]})

        executed_tools: list[dict[str, Any]] = []
        # Allow up to 3 tool-call rounds so multi-step flows (get -> update -> reply) succeed cleanly.
        for _ in range(3):
            reply_msg = self.ollama.chat(messages, tools=TOOL_SCHEMAS, temperature=0.2)
            tool_calls = reply_msg.get("tool_calls") or []
            if not tool_calls:
                content = (reply_msg.get("content") or "").strip()
                return content or "I'm here to help—could you share a bit more detail about your issue?", executed_tools

            messages.append(reply_msg)
            for tc in tool_calls:
                fn = tc.get("function") or {}
                tool_name = str(fn.get("name") or "")
                tool_args = _parse_args(fn.get("arguments"))
                result = self.execute_tool(session_id, tool_name, tool_args)
                executed_tools.append({"name": tool_name, "args": tool_args, "result": result})
                messages.append(
                    {
                        "role": "tool",
                        "content": json.dumps(result),
                    }
                )

        # Final synthesis without tools if loop maxed out
        final_msg = self.ollama.chat(messages, tools=None, temperature=0.2)
        return (final_msg.get("content") or "").strip(), executed_tools

    def _run_fallback_turn(self, session_id: str, user_message: str, history: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
        """Deterministic fallback engine so reviewers can test all ticketing & escalation flows even if Ollama is offline."""
        lower = user_message.lower()
        executed_tools: list[dict[str, Any]] = []
        ticket_match = TICKET_ID_RE.search(user_message)
        order_match = ORDER_ID_RE.search(user_message)
        email_match = EMAIL_RE.search(user_message)

        # 1. Existing ticket update or status lookup
        if ticket_match:
            tid = ticket_match.group(1).upper()
            lookup = self.execute_tool(session_id, "get_ticket", {"ticket_id": tid})
            executed_tools.append({"name": "get_ticket", "args": {"ticket_id": tid}, "result": lookup})
            if not lookup.get("ok"):
                return f"I couldn't find ticket **{tid}**. Could you double-check the ticket ID or share the email/order ID used?", executed_tools
            ticket = lookup["tickets"][0]
            if any(w in lower for w in ["add note", "update", "note:", "also", "still", "change", "urgent"]):
                upd_args: dict[str, Any] = {"ticket_id": ticket["ticket_id"], "note": user_message}
                if "urgent" in lower:
                    upd_args["priority"] = "urgent"
                upd = self.execute_tool(session_id, "update_ticket", upd_args)
                executed_tools.append({"name": "update_ticket", "args": upd_args, "result": upd})
                return (
                    f"I updated ticket **{ticket['ticket_id']}** ({ticket['title']}) with your note. "
                    f"Current status is **{ticket['status']}** and priority is **{upd['ticket']['priority']}**."
                ), executed_tools
            notes_info = f" Latest note: \"{ticket['notes'][-1]['note']}\"" if ticket.get("notes") else ""
            return (
                f"Here's the status for **{ticket['ticket_id']}** — *{ticket['title']}*: "
                f"status **{ticket['status']}**, priority **{ticket['priority']}**, category **{ticket['category']}**.{notes_info} "
                "Would you like me to add a note or escalate this to a specialist?"
            ), executed_tools

        if (email_match or order_match) and any(
            w in lower for w in ["status", "ticket", "happening", "check", "where", "find", "update"]
        ):
            args: dict[str, Any] = {}
            if email_match:
                args["customer_email"] = email_match.group(1)
            if order_match:
                args["order_id"] = order_match.group(1).upper()
            lookup = self.execute_tool(session_id, "get_ticket", args)
            executed_tools.append({"name": "get_ticket", "args": args, "result": lookup})
            if lookup.get("ok"):
                lines = [
                    f"- **{t['ticket_id']}** ({t['status']}, {t['priority']}): {t['title']}"
                    for t in lookup["tickets"][:3]
                ]
                return "I found these tickets for you:\n" + "\n".join(lines) + "\nLet me know if you want to add a note to any of them.", executed_tools

        # 2. Policy Q&A without creating unnecessary tickets
        if "password" in lower and ("expire" in lower or "reset" in lower):
            return (
                "Password reset links expire after **30 minutes**. "
                "For security, please never share your password or OTP. "
                "If your account is locked, tell me and I'll escalate it to our security team right away."
            ), executed_tools
        if "return policy" in lower or ("return" in lower and "window" in lower):
            return (
                f"{self.brand_name} accepts returns within **30 days of delivery** for unused items in original packaging. "
                "Refunds take **5–7 business days** after inspection. Would you like to open a return ticket?"
            ), executed_tools
        if "shipping" in lower and ("how long" in lower or "free" in lower or "policy" in lower):
            return (
                "Standard shipping takes **3–5 business days** (free over ₹999 / $50), and express shipping takes **1–2 business days**. "
                "If an order is over 3 business days late, share your order ID and email so I can open a high-priority ticket."
            ), executed_tools

        # 3. Create ticket when concrete issue details are present
        issue_keywords = {
            "refund": "refund",
            "damaged": "refund",
            "broken": "technical",
            "defective": "refund",
            "delayed": "order",
            "late": "order",
            "cancel": "order",
            "missing": "order",
            "charge": "billing",
            "invoice": "billing",
            "login": "account",
            "bug": "technical",
        }
        matched_cat = next((cat for kw, cat in issue_keywords.items() if kw in lower), None)
        if matched_cat and (order_match or email_match or len(user_message.split()) >= 6):
            priority = "high" if any(w in lower for w in ["damaged", "broken", "delayed", "late", "missing", "4 day", "5 day"]) else "medium"
            title = user_message.strip().rstrip(".")[:72]
            args = {
                "title": title,
                "description": user_message.strip(),
                "category": matched_cat,
                "priority": priority,
                "customer_email": email_match.group(1) if email_match else None,
                "order_id": order_match.group(1).upper() if order_match else None,
            }
            created = self.execute_tool(session_id, "create_ticket", args)
            executed_tools.append({"name": "create_ticket", "args": args, "result": created})
            t = created["ticket"]
            return (
                f"I've opened ticket **{t['ticket_id']}** (*{t['category']}*, priority **{t['priority']}**, status **{t['status']}**) for you. "
                "You can reference this ticket ID anytime to check status or add updates. Is there anything else I should attach to it?"
            ), executed_tools

        return (
            f"Hi! I'm {self.brand_name}'s support assistant. I can help with order delays, returns/refunds (within 30 days), "
            "password resets, or checking an existing ticket (e.g., `NC-1042A1`). "
            "Could you share your **order ID / ticket ID** and a quick summary of what's happening?"
        ), executed_tools

    def handle_message(self, session_id: str, user_message: str) -> dict[str, Any]:
        clean_msg = user_message.strip()
        if not clean_msg:
            return {"reply": "Please enter a message so I can help.", "tool_calls": [], "mode": "guardrail"}

        self.db.append_message(session_id, "user", clean_msg)
        history = self.db.get_history(session_id, limit=20)
        tool_calls_log: list[dict[str, Any]] = []
        mode = "ollama"

        # Always check hard safety/escalation guardrails first so human handoffs never fail.
        guardrail = _detect_guardrail_trigger(clean_msg)
        if guardrail:
            ticket_match = TICKET_ID_RE.search(clean_msg)
            order_match = ORDER_ID_RE.search(clean_msg)
            email_match = EMAIL_RE.search(clean_msg)
            ticket_id = ticket_match.group(1).upper() if ticket_match else None

            if not ticket_id:
                create_res = self.execute_tool(
                    session_id,
                    "create_ticket",
                    {
                        "title": f"Escalated: {guardrail['reason']}"[:100],
                        "description": clean_msg,
                        "category": guardrail["category"],
                        "priority": guardrail["priority"],
                        "customer_email": email_match.group(1) if email_match else None,
                        "order_id": order_match.group(1).upper() if order_match else None,
                    },
                )
                tool_calls_log.append({"name": "create_ticket", "args": {"category": guardrail["category"], "priority": guardrail["priority"]}, "result": create_res})
                ticket_id = create_res["ticket"]["ticket_id"]

            recent_user_msgs = " | ".join(m["content"] for m in history if m["role"] == "user")[-400:]
            summary = f"{guardrail['reason']}. Ticket: {ticket_id}. Customer context: {recent_user_msgs}"
            esc_args = {
                "ticket_id": ticket_id,
                "reason": guardrail["reason"],
                "sentiment": guardrail["sentiment"],
                "priority": guardrail["priority"],
                "summary": summary,
            }
            esc_res = self.execute_tool(session_id, "escalate", esc_args)
            tool_calls_log.append({"name": "escalate", "args": esc_args, "result": esc_res})
            esc_id = esc_res["escalation"]["escalation_id"]
            reply = (
                f"I've escalated this to a human specialist right away (**{esc_id}**, linked to ticket **{ticket_id}**, "
                f"priority **{guardrail['priority']}**). I passed along a summary of your conversation so you won't need to repeat yourself."
            )
            mode = "guardrail_escalation"
        else:
            if self.ollama.is_available(timeout=1.5):
                try:
                    reply, tool_calls_log = self._run_ollama_turn(session_id, history)
                    mode = "ollama"
                except OllamaError:
                    reply, tool_calls_log = self._run_fallback_turn(session_id, clean_msg, history)
                    mode = "fallback"
            else:
                reply, tool_calls_log = self._run_fallback_turn(session_id, clean_msg, history)
                mode = "fallback"

        self.db.append_message(session_id, "assistant", reply, tool_calls=tool_calls_log or None)
        return {
            "session_id": session_id,
            "reply": reply,
            "tool_calls": tool_calls_log,
            "mode": mode,
            "model": self.ollama.model if mode == "ollama" else "deterministic-fallback",
        }
