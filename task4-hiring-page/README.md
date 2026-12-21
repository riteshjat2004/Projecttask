# Task 4: AI Native Innovator Hiring Landing Page

Responsive public landing page pitching the **AI Native Innovator** role, paired with a validated interest form, optional resume upload, duplicate-email protection, honeypot spam guard, rate limiting, thank-you state, timestamped storage, optional webhook notification (Slack / Google Sheets), and a token-gated `/admin` review console with CSV export.

## Features
- **Single-source config:** Edit [`config/site.json`](config/site.json) to customize company name, role title, highlights, and copy.
- **Form fields:** Full Name, Email, Phone, Current Role, LinkedIn/GitHub/Portfolio URL, "Why are you a great fit?", and optional Resume (`.pdf`/`.doc`/`.docx`, max 5 MB).
- **Client + server validation:** Friendly field-level errors, duplicate-email check (`409`), honeypot spam field, and IP rate limiting.
- **Reliable storage:** Timestamped atomic writes to `data/submissions.json` + uploads in `data/uploads/`. Optional webhook via `TASK4_WEBHOOK_URL` in `.env` (Slack/Google Apps Script/Make).
- **Admin console:** Open `/admin` with `TASK4_ADMIN_TOKEN` (default local token: `dev-admin-123`) to review candidates, download resumes, and export CSV.

## Run Locally
```powershell
cd d:\Projecttask\task4-hiring-page
uvicorn server.main:app --reload --port 3004
```
- Landing page: `http://localhost:3004`
- Admin console: `http://localhost:3004/admin`
