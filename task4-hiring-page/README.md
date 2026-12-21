# Task 4: AI Native Innovator Hiring Landing Page

Responsive public landing page pitching the **AI Native Innovator** role, paired with a validated interest form (including resume upload), duplicate protection, honeypot spam guard, confirmation state, and persistent timestamped storage with an admin review view.

## Planned Architecture
- `config/site.json` — Single source of truth for brand name, role pitch, perks, and copy.
- `server/` — Lightweight API server handling validation, file upload persistence, duplicate checks, optional webhook notification (Slack/Google Sheets), and token-gated admin export.
- `public/` — Responsive landing page UI (mobile-first, high-craft visual design, accessible form validation, thank-you state).
- `data/` — Local JSON/SQLite submissions store + uploaded resumes (gitignored for privacy).

## Production Deploy Note
For public deployment (e.g., Vercel / Netlify / Render), swap `TASK4_STORAGE_MODE` from `local` to a durable backend (Supabase or Google Sheets webhook) so serverless restarts never lose submissions.
