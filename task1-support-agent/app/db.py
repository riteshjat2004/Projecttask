"""SQLite schema and repository helpers for Task 1 ticketing & escalations."""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "support.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_email TEXT,
    customer_name TEXT,
    order_id TEXT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('order', 'refund', 'account', 'technical', 'billing', 'general')),
    priority TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    status TEXT NOT NULL CHECK (status IN ('open', 'in_progress', 'waiting_customer', 'escalated', 'resolved', 'closed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ticket_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT NOT NULL,
    author TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (ticket_id) REFERENCES tickets (ticket_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS escalations (
    escalation_id TEXT PRIMARY KEY,
    ticket_id TEXT,
    session_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    sentiment TEXT NOT NULL,
    summary TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_human',
    created_at TEXT NOT NULL,
    FOREIGN KEY (ticket_id) REFERENCES tickets (ticket_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'tool', 'system')),
    content TEXT NOT NULL,
    tool_calls_json TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tickets_email ON tickets (customer_email);
CREATE INDEX IF NOT EXISTS idx_tickets_order ON tickets (order_id);
CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations (session_id);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_ticket_id() -> str:
    return f"NC-{uuid.uuid4().hex[:6].upper()}"


def generate_escalation_id() -> str:
    return f"ESC-{uuid.uuid4().hex[:6].upper()}"


class SupportDatabase:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def create_ticket(self, payload: dict[str, Any]) -> dict[str, Any]:
        ticket_id = generate_ticket_id()
        now = utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_email, customer_name, order_id,
                    title, description, category, priority, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ticket_id,
                    payload.get("customer_email"),
                    payload.get("customer_name"),
                    payload.get("order_id"),
                    payload["title"],
                    payload["description"],
                    payload.get("category", "general"),
                    payload.get("priority", "medium"),
                    payload.get("status", "open"),
                    now,
                    now,
                ),
            )
        return self.get_ticket(ticket_id) or {"ticket_id": ticket_id}

    def get_ticket(self, ticket_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM tickets WHERE UPPER(ticket_id) = UPPER(?)", (ticket_id,)
            ).fetchone()
            if not row:
                return None
            notes = conn.execute(
                "SELECT author, note, created_at FROM ticket_notes WHERE ticket_id = ? ORDER BY id ASC",
                (row["ticket_id"],),
            ).fetchall()
            result = dict(row)
            result["notes"] = [dict(n) for n in notes]
            return result

    def find_tickets(self, customer_email: str | None = None, order_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM tickets WHERE 1=1"
        params: list[Any] = []
        if customer_email:
            query += " AND LOWER(customer_email) = LOWER(?)"
            params.append(customer_email)
        if order_id:
            query += " AND UPPER(order_id) = UPPER(?)"
            params.append(order_id)
        query += " ORDER BY updated_at DESC LIMIT 20"
        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def update_ticket(
        self,
        ticket_id: str,
        *,
        status: str | None = None,
        priority: str | None = None,
        note: str | None = None,
        author: str = "ai_agent",
    ) -> dict[str, Any] | None:
        existing = self.get_ticket(ticket_id)
        if not existing:
            return None
        canonical_id = existing["ticket_id"]
        now = utc_now()
        with self.connect() as conn:
            if status or priority:
                conn.execute(
                    """
                    UPDATE tickets
                    SET status = COALESCE(?, status),
                        priority = COALESCE(?, priority),
                        updated_at = ?
                    WHERE ticket_id = ?
                    """,
                    (status, priority, now, canonical_id),
                )
            if note:
                conn.execute(
                    "INSERT INTO ticket_notes (ticket_id, author, note, created_at) VALUES (?, ?, ?, ?)",
                    (canonical_id, author, note, now),
                )
                conn.execute("UPDATE tickets SET updated_at = ? WHERE ticket_id = ?", (now, canonical_id))
        return self.get_ticket(canonical_id)

    def create_escalation(self, payload: dict[str, Any]) -> dict[str, Any]:
        escalation_id = generate_escalation_id()
        now = utc_now()
        ticket_id = payload.get("ticket_id")
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO escalations (
                    escalation_id, ticket_id, session_id, reason, sentiment, summary, priority, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_human', ?)
                """,
                (
                    escalation_id,
                    ticket_id,
                    payload["session_id"],
                    payload["reason"],
                    payload.get("sentiment", "neutral"),
                    payload["summary"],
                    payload.get("priority", "high"),
                    now,
                ),
            )
            if ticket_id:
                conn.execute(
                    "UPDATE tickets SET status = 'escalated', priority = ?, updated_at = ? WHERE UPPER(ticket_id) = UPPER(?)",
                    (payload.get("priority", "high"), now, ticket_id),
                )
        return {
            "escalation_id": escalation_id,
            "ticket_id": ticket_id,
            "status": "pending_human",
            "created_at": now,
        }

    def list_tickets(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tickets ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
            tickets: list[dict[str, Any]] = []
            for r in rows:
                item = dict(r)
                notes = conn.execute(
                    "SELECT author, note, created_at FROM ticket_notes WHERE ticket_id = ? ORDER BY id ASC",
                    (item["ticket_id"],),
                ).fetchall()
                item["notes"] = [dict(n) for n in notes]
                tickets.append(item)
            return tickets

    def list_escalations(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM escalations ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def resolve_escalation(self, escalation_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM escalations WHERE escalation_id = ?", (escalation_id,)
            ).fetchone()
            if not row:
                return None
            conn.execute(
                "UPDATE escalations SET status = 'resolved' WHERE escalation_id = ?",
                (escalation_id,),
            )
            if row["ticket_id"]:
                conn.execute(
                    "UPDATE tickets SET status = 'in_progress', updated_at = ? WHERE ticket_id = ?",
                    (utc_now(), row["ticket_id"]),
                )
            updated = conn.execute(
                "SELECT * FROM escalations WHERE escalation_id = ?", (escalation_id,)
            ).fetchone()
            return dict(updated) if updated else None

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
    ) -> None:
        import json

        with self.connect() as conn:
            conn.execute(
                "INSERT INTO conversations (session_id, role, content, tool_calls_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    session_id,
                    role,
                    content,
                    json.dumps(tool_calls) if tool_calls else None,
                    utc_now(),
                ),
            )

    def get_history(self, session_id: str, limit: int = 24) -> list[dict[str, Any]]:
        import json

        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content, tool_calls_json, created_at
                FROM conversations
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        history = []
        for r in reversed(rows):
            history.append(
                {
                    "role": r["role"],
                    "content": r["content"],
                    "tool_calls": json.loads(r["tool_calls_json"]) if r["tool_calls_json"] else None,
                    "created_at": r["created_at"],
                }
            )
        return history

    def clear_session(self, session_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))

    def get_stats(self) -> dict[str, int]:
        with self.connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
            open_count = conn.execute(
                "SELECT COUNT(*) FROM tickets WHERE status IN ('open', 'in_progress', 'waiting_customer')"
            ).fetchone()[0]
            escalated = conn.execute(
                "SELECT COUNT(*) FROM tickets WHERE status = 'escalated'"
            ).fetchone()[0]
            pending_esc = conn.execute(
                "SELECT COUNT(*) FROM escalations WHERE status = 'pending_human'"
            ).fetchone()[0]
            resolved = conn.execute(
                "SELECT COUNT(*) FROM tickets WHERE status IN ('resolved', 'closed')"
            ).fetchone()[0]
            return {
                "total_tickets": total,
                "open_tickets": open_count,
                "escalated_tickets": escalated,
                "pending_escalations": pending_esc,
                "resolved_tickets": resolved,
            }

    def seed_demo_data(self) -> None:
        """Seed two realistic starter tickets on first run so the dashboard isn't empty."""
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
            if count > 0:
                return
            now = utc_now()
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_email, customer_name, order_id,
                    title, description, category, priority, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "NC-1042A1",
                    "aarav@example.com",
                    "Aarav Mehta",
                    "ORD-8821",
                    "Express shipment delayed by 4 days",
                    "Order ORD-8821 (wireless headphones) was promised in 2 days and has not moved past Pune hub.",
                    "order",
                    "high",
                    "in_progress",
                    now,
                    now,
                ),
            )
            conn.execute(
                "INSERT INTO ticket_notes (ticket_id, author, note, created_at) VALUES (?, ?, ?, ?)",
                ("NC-1042A1", "ai_agent", "Courier tracking escalated with logistics partner.", now),
            )
            conn.execute(
                """
                INSERT INTO tickets (
                    ticket_id, customer_email, customer_name, order_id,
                    title, description, category, priority, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "NC-2089B4",
                    "priya@example.com",
                    "Priya Nair",
                    "ORD-7910",
                    "Refund status for unopened keyboard",
                    "Returned within 30-day window; item inspection completed yesterday.",
                    "refund",
                    "medium",
                    "waiting_customer",
                    now,
                    now,
                ),
            )

