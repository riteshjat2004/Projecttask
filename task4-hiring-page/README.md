# Task 4: AI Native Innovator Hiring Landing Page

A polished, mobile-responsive hiring landing page for the **AI Native Innovator** role paired with a validated interest form, optional resume upload, spam/duplicate protection, atomic timestamped storage, confirmation state, optional webhook alerts, and a token-gated `/admin` review console with CSV export.

## What Was Built

- **Editorial Landing Page** ([`public/index.html`](public/index.html), [`public/styles.css`](public/styles.css), [`public/app.js`](public/app.js)):
  - Light editorial theme (warm ivory `#faf8f4`, deep ink `#111318`, cobalt accent `#2454ff`) with clean responsive grids for desktop and mobile.
  - Hydrates dynamically from [`config/site.json`](config/site.json) so brand name, role title, location, pitch, and bullet highlights update in one file.
  - Covers role pitch, *"What You'll Do"*, *"Who It's For"*, *"Why this role is exciting"*, and an inline interest form.
- **Interest Form & Validation** ([`server/main.py`](server/main.py)):
  - Fields: **Full Name**, **Email Address**, **Phone Number**, **Current Role**, **LinkedIn / GitHub / Portfolio URL**, **"Why are you a great fit?"** (min 30 chars with live counter), and optional **Resume Upload** (`.pdf`, `.doc`, `.docx`, max `5 MB`).
  - Matching client-side and server-side validation returning friendly field-level error messages (`422`).
  - **Duplicate-email protection** (`409`) referencing the original submission date and ID.
  - **Spam protection:** Hidden honeypot field (`website`) + in-memory per-IP rate limiting (8 requests / 5 minutes).
  - **Thank-you confirmation state** displaying a unique reference ID (`APP-XXXXXX`).
- **Storage & Admin Review Console** ([`public/admin.html`](public/admin.html)):
  - Atomic JSON writes (`tmp` → `replace`) to `data/submissions.json` with UTC ISO timestamps; resumes saved safely with randomized names in `data/uploads/`.
  - Optional webhook notification (`TASK4_WEBHOOK_URL` in `.env`) for Slack, Google Apps Script / Sheets, or Make alerts.
  - Token-gated `/admin` view showing a review table, portfolio links, resume downloads, and **one-click CSV export**.

## Project Structure

```text
task4-hiring-page/
├── config/
│   └── site.json            # Single source of truth for brand & role copy
├── data/
│   ├── submissions.json     # Timestamped submissions (gitignored)
│   └── uploads/             # Uploaded resumes (gitignored)
├── public/
│   ├── index.html           # Public hiring landing page & interest form
│   ├── admin.html           # Token-gated hiring team review console
│   ├── styles.css           # Responsive editorial design system
│   └── app.js               # Hydration, validation, submit & thank-you UX
├── server/
│   └── main.py              # FastAPI backend, uploads, validation, admin & CSV
├── tests/
│   └── test_smoke.py        # End-to-end API & validation smoke test
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| `GET` | `/` | Public | Serves the landing page |
| `GET` | `/admin` | Public shell | Serves the admin login & review console |
| `GET` | `/api/site` | Public | Returns `config/site.json` |
| `GET` | `/api/health` | Public | Health check & submission count |
| `POST` | `/api/apply` | Public | Validates & stores multipart form + optional resume |
| `GET` | `/api/admin/submissions` | `X-Admin-Token` / `?token=` | Lists all timestamped submissions |
| `GET` | `/api/admin/submissions.csv` | `X-Admin-Token` / `?token=` | Downloads submissions as CSV |
| `GET` | `/api/admin/resumes/{file}` | `X-Admin-Token` / `?token=` | Downloads an uploaded resume |

## Setup & Run

```powershell
cd task4-hiring-page
pip install -r requirements.txt
uvicorn server.main:app --reload --port 3004
```
- Landing page: `http://127.0.0.1:3004`
- Admin console: `http://127.0.0.1:3004/admin` (default local `TASK4_ADMIN_TOKEN`: **`dev-admin-123`**)

## Deploying Publicly

To deploy live on a platform like Render, Railway, or Fly.io, set a strong `TASK4_ADMIN_TOKEN` and optionally `TASK4_WEBHOOK_URL` (e.g., Google Sheets Apps Script or Slack incoming webhook). On stateless serverless hosts (Vercel/Netlify), pair `POST /api/apply` with an external store such as Supabase, MongoDB Atlas, or Google Sheets so submissions persist across cold starts.

## Verification

`python tests/test_smoke.py` — **all passed**:
- Landing page, `/admin`, and `/api/site` serving
- Field-level `422` validation on invalid name/email/phone/URL/pitch
- Valid multipart submission with PDF resume returning `APP-XXXXXX`
- Duplicate email rejection (`409`)
- Unauthorized admin rejection (`401`), authorized listing, resume download, and CSV export
