"""FastAPI backend for Task 4: AI Native Innovator hiring landing page, form validation, uploads, and admin review."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import secrets
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import load_root_env

load_root_env()

APP_DIR = Path(__file__).resolve().parent
BASE_DIR = APP_DIR.parent
PUBLIC_DIR = BASE_DIR / "public"
CONFIG_PATH = BASE_DIR / "config" / "site.json"
DATA_DIR = BASE_DIR / "data"
SUBMISSIONS_PATH = DATA_DIR / "submissions.json"
UPLOADS_DIR = DATA_DIR / "uploads"

ADMIN_TOKEN = os.getenv("TASK4_ADMIN_TOKEN", "dev-admin-123")
WEBHOOK_URL = os.getenv("TASK4_WEBHOOK_URL", "").strip()
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx"}
MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?[\d\s\-()]{8,20}$")
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)

# Simple in-memory rate limit (IP -> list of epoch timestamps)
_SUBMIT_LOG: dict[str, list[float]] = {}

app = FastAPI(title="AI Native Innovator — Hiring Landing Page", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _load_site_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _load_submissions() -> list[dict[str, Any]]:
    if not SUBMISSIONS_PATH.exists():
        return []
    try:
        data = json.loads(SUBMISSIONS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _save_submissions(records: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = SUBMISSIONS_PATH.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_path.replace(SUBMISSIONS_PATH)


def _check_admin(token_header: str | None, token_query: str | None) -> None:
    provided = (token_header or token_query or "").strip()
    if not provided or not secrets.compare_digest(provided, ADMIN_TOKEN):
        raise HTTPException(status_code=401, detail="Invalid or missing admin token.")


def _check_rate_limit(client_ip: str, limit: int = 8, window_sec: int = 300) -> None:
    now = time.time()
    recent = [ts for ts in _SUBMIT_LOG.get(client_ip, []) if now - ts < window_sec]
    if len(recent) >= limit:
        raise HTTPException(status_code=429, detail="Too many submissions from this connection. Please wait a few minutes.")
    recent.append(now)
    _SUBMIT_LOG[client_ip] = recent


async def _notify_webhook(record: dict[str, Any]) -> None:
    if not WEBHOOK_URL:
        return
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            await client.post(
                WEBHOOK_URL,
                json={
                    "text": (
                        f"New AI Native Innovator application: {record['name']} ({record['email']}) — "
                        f"{record['current_role']} | {record['portfolio_url']}"
                    ),
                    "record": record,
                },
            )
    except httpx.HTTPError:
        pass


@app.get("/api/site")
def get_site_config() -> dict[str, Any]:
    return _load_site_config()


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "submissions_count": len(_load_submissions())}


@app.post("/api/apply")
async def submit_application(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    portfolio_url: str = Form(...),
    current_role: str = Form(...),
    why_fit: str = Form(...),
    website: str = Form(""),  # Honeypot spam field
    resume: UploadFile | None = File(None),
) -> dict[str, Any]:
    # Honeypot trap — silently pretend success to deter bots
    if website.strip():
        return {"ok": True, "submission_id": "APP-IGNORED", "message": "Thanks for your interest!"}

    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    errors: dict[str, str] = {}
    name_clean = name.strip()
    email_clean = email.strip().lower()
    phone_clean = phone.strip()
    url_clean = portfolio_url.strip()
    role_clean = current_role.strip()
    why_clean = why_fit.strip()

    if len(name_clean) < 2:
        errors["name"] = "Please enter your full name."
    if not EMAIL_RE.match(email_clean):
        errors["email"] = "Please enter a valid email address."
    digits_only = re.sub(r"\D", "", phone_clean)
    if not PHONE_RE.match(phone_clean) or len(digits_only) < 8 or len(digits_only) > 15:
        errors["phone"] = "Please enter a valid phone number (with country code if outside India)."
    if not URL_RE.match(url_clean):
        errors["portfolio_url"] = "Please provide a full URL starting with https:// or http://."
    if len(role_clean) < 2:
        errors["current_role"] = "Please share your current role or background."
    if len(why_clean) < 30:
        errors["why_fit"] = "Tell us a bit more — at least 30 characters about what you've built."

    resume_filename: str | None = None
    resume_original: str | None = None
    if resume and resume.filename:
        ext = Path(resume.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            errors["resume"] = "Resume must be a PDF, DOC, or DOCX file."
        else:
            raw_bytes = await resume.read()
            if len(raw_bytes) > MAX_RESUME_BYTES:
                errors["resume"] = "Resume file must be 5 MB or smaller."
            elif not errors:
                UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                resume_original = Path(resume.filename).name
                safe_name = f"{uuid.uuid4().hex[:10]}{ext}"
                (UPLOADS_DIR / safe_name).write_bytes(raw_bytes)
                resume_filename = safe_name

    if errors:
        raise HTTPException(status_code=422, detail={"message": "Please fix the highlighted fields.", "errors": errors})

    records = _load_submissions()
    # Duplicate email protection
    existing = next((r for r in records if r.get("email") == email_clean), None)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "We already received an application with this email address.",
                "errors": {"email": f"Already submitted on {existing['submitted_at'][:10]} (Ref: {existing['submission_id']})."},
            },
        )

    submission_id = f"APP-{uuid.uuid4().hex[:6].upper()}"
    record = {
        "submission_id": submission_id,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "name": name_clean,
        "email": email_clean,
        "phone": phone_clean,
        "portfolio_url": url_clean,
        "current_role": role_clean,
        "why_fit": why_clean,
        "resume_original_name": resume_original,
        "resume_stored_name": resume_filename,
        "status": "new",
    }
    records.insert(0, record)
    _save_submissions(records)
    await _notify_webhook(record)

    return {
        "ok": True,
        "submission_id": submission_id,
        "submitted_at": record["submitted_at"],
        "message": f"Thank you, {name_clean}! Your application has been recorded.",
    }


@app.get("/api/admin/submissions")
def admin_list_submissions(
    x_admin_token: str | None = Header(None),
    token: str | None = Query(None),
) -> dict[str, Any]:
    _check_admin(x_admin_token, token)
    items = _load_submissions()
    return {"total": len(items), "submissions": items}


@app.get("/api/admin/submissions.csv")
def admin_export_csv(
    x_admin_token: str | None = Header(None),
    token: str | None = Query(None),
) -> StreamingResponse:
    _check_admin(x_admin_token, token)
    items = _load_submissions()
    buf = io.StringIO()
    fields = [
        "submission_id",
        "submitted_at",
        "name",
        "email",
        "phone",
        "current_role",
        "portfolio_url",
        "why_fit",
        "resume_original_name",
        "status",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(items)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="ai-native-innovator-submissions.csv"'},
    )


@app.get("/api/admin/resumes/{stored_name}")
def admin_download_resume(
    stored_name: str,
    x_admin_token: str | None = Header(None),
    token: str | None = Query(None),
) -> FileResponse:
    _check_admin(x_admin_token, token)
    safe = Path(stored_name).name
    target = UPLOADS_DIR / safe
    if not target.exists():
        raise HTTPException(status_code=404, detail="Resume file not found.")
    return FileResponse(target, filename=safe)


if PUBLIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=PUBLIC_DIR), name="static")


@app.get("/")
def landing_page() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "index.html")


@app.get("/admin")
def admin_page() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "admin.html")
