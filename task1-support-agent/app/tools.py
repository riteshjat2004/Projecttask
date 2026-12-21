"""LLM tool specifications for Task 1 (create_ticket, get_ticket, update_ticket, escalate)."""

from __future__ import annotations

TOOL_SCHEMAS: list[dict] = [
    {
        "name": "create_ticket",
        "description": "Open a new customer support ticket once enough issue details are collected.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short summary of the customer issue."},
                "description": {"type": "string", "description": "Full issue details gathered from conversation."},
                "category": {
                    "type": "string",
                    "enum": ["order", "refund", "account", "technical", "billing", "general"],
                },
                "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                "customer_email": {"type": "string"},
                "customer_name": {"type": "string"},
                "order_id": {"type": "string"},
            },
            "required": ["title", "description", "category", "priority"],
        },
    },
    {
        "name": "get_ticket",
        "description": "Look up an existing ticket by ticket_id, or search by customer_email / order_id.",
        "parameters": {
            "type": "object",
            "properties": {
                "ticket_id": {"type": "string"},
                "customer_email": {"type": "string"},
                "order_id": {"type": "string"},
            },
        },
    },
    {
        "name": "update_ticket",
        "description": "Add a customer note or update status/priority on an existing ticket.",
        "parameters": {
            "type": "object",
            "properties": {
                "ticket_id": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ["open", "in_progress", "waiting_customer", "escalated", "resolved", "closed"],
                },
                "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                "note": {"type": "string"},
            },
            "required": ["ticket_id"],
        },
    },
    {
        "name": "escalate",
        "description": (
            "Hand off the conversation to a human agent with a concise summary when the customer asks for a person, "
            "is frustrated, or the request is outside AI policy limits."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ticket_id": {"type": "string"},
                "reason": {"type": "string"},
                "sentiment": {"type": "string", "enum": ["calm", "neutral", "frustrated", "angry"]},
                "priority": {"type": "string", "enum": ["medium", "high", "urgent"]},
                "summary": {"type": "string", "description": "Context handoff summary so the human does not restart."},
            },
            "required": ["reason", "sentiment", "priority", "summary"],
        },
    },
]
