"""Smoke tests for Task 4 hiring landing page API, validation, duplicate protection, uploads, and admin export."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from fastapi.testclient import TestClient

from server import main as srv


def main() -> None:
    tmp_dir = Path(tempfile.mkdtemp())
    srv.DATA_DIR = tmp_dir
    srv.SUBMISSIONS_PATH = tmp_dir / "submissions.json"
    srv.UPLOADS_DIR = tmp_dir / "uploads"

    client = TestClient(srv.app)

    # Landing & admin pages serve
    assert client.get("/").status_code == 200
    assert client.get("/admin").status_code == 200
    assert client.get("/api/site").json()["roleTitle"] == "AI Native Innovator"

    # Reject bad email / phone / short pitch
    bad = client.post(
        "/api/apply",
        data={
            "name": "A",
            "email": "not-an-email",
            "phone": "123",
            "portfolio_url": "linkedin.com/in/bad",
            "current_role": "Dev",
            "why_fit": "short",
        },
    )
    assert bad.status_code == 422, bad.text
    errs = bad.json()["detail"]["errors"]
    assert {"name", "email", "phone", "portfolio_url", "why_fit"}.issubset(errs.keys())

    # Valid submission with PDF resume
    ok = client.post(
        "/api/apply",
        data={
            "name": "Rhea Kapoor",
            "email": "rhea@example.com",
            "phone": "+91 98765 43210",
            "portfolio_url": "https://github.com/rheakapoor",
            "current_role": "AI Product Engineer",
            "why_fit": "I built an autonomous support agent and RAG news pipeline with local LLMs end to end.",
        },
        files={"resume": ("rhea_cv.pdf", b"%PDF-1.4 sample resume", "application/pdf")},
    )
    assert ok.status_code == 200, ok.text
    ref = ok.json()["submission_id"]
    assert ref.startswith("APP-")

    # Duplicate email blocked
    dup = client.post(
        "/api/apply",
        data={
            "name": "Rhea Kapoor",
            "email": "RHEA@example.com",
            "phone": "+91 98765 43210",
            "portfolio_url": "https://github.com/rheakapoor",
            "current_role": "AI Product Engineer",
            "why_fit": "Submitting again to test duplicate protection logic in the backend.",
        },
    )
    assert dup.status_code == 409, dup.text

    # Admin auth & CSV export
    assert client.get("/api/admin/submissions").status_code == 401
    lst = client.get("/api/admin/submissions", headers={"X-Admin-Token": srv.ADMIN_TOKEN})
    assert lst.status_code == 200 and lst.json()["total"] == 1
    stored = lst.json()["submissions"][0]["resume_stored_name"]
    assert stored and client.get(f"/api/admin/resumes/{stored}?token={srv.ADMIN_TOKEN}").status_code == 200
    csv_resp = client.get(f"/api/admin/submissions.csv?token={srv.ADMIN_TOKEN}")
    assert csv_resp.status_code == 200 and "rhea@example.com" in csv_resp.text

    print("Task 4 smoke tests: ALL PASSED")


if __name__ == "__main__":
    main()
