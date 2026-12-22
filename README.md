> **D4 integration update · 16 December 2026.** Use the [current validation and sign-in guide](tests/d4/README.md). The earlier snapshot below predates the fixes.

# 🚀 ReviewPulse

**An Autonomous AI Assistant for App Store Review Analysis & Task Assignment**

ReviewPulse groups related feedback and turns recurring problems and feature requests into Kanban tasks. This branch connects the AI pipeline to the team's App Router UI and a single-project FastAPI demo.

---

## ✨ Key Features
- **AI analysis** uses Gemini to categorize reviews and infer sentiment, a signed score and an evidence-based possible cause. Insufficient evidence cannot generate a card.
- **Task generation** groups similar findings and creates a prioritized card for at least three related reviews. Matching cards retain workflow state.
- **Board** runs analysis, displays its summary and retries pending reviews. Status buttons persist changes in SQLite. Drag-and-drop is a separate frontend milestone.
- **Reviews and Analytics** read saved API results. Pending reviews stay out of current sentiment and category counts.

## 🛠️ Tech Stack
- **Backend:** Python, FastAPI
- **Frontend:** Next.js (React, TypeScript, Tailwind CSS)
- **AI / LLM:** Google Gemini API
- **Database:** SQLite (local development)

## 📁 Project Structure
```
backend/            FastAPI app, database, schemas, tests
backend/services/   AI modules: review analysis, clustering, task generation
frontend/           Next.js user interface
data/               20 demo reviews and a separate 30-case evaluation dataset
TEAM_PLAN.md        Who owns which files and the 10-day plan
API_CONTRACT.md     Data formats shared by frontend, backend and AI modules
```

> **Local demo.** SQLite seeds synthetic project 1 on an empty database. Set `REVIEWPULSE_DEMO_PASSWORD` before first startup to sign in as `pm@reviewpulse.local`, or register and create a project. See the [final validation](FINAL_VALIDATION.md), [integration guide](INTEGRATION_GUIDE.md), [test results](TEST_REPORT.md), [accuracy report](ACCURACY_REPORT.md) and [requirements review](REQUIREMENTS_REVIEW.md).

---

## 💻 Setup and Local Installation

Use Python 3.10+ and Node.js 20.9+ (Node.js 22 or newer recommended). The integration checks used Python 3.14 and Node.js 26. Run from the repository root on a checkout containing the AI changes. These POSIX commands reserve separate ports for the integration copy.

1. Start the backend in the first terminal.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
GEMINI_API_KEY='' python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

Use [health](http://127.0.0.1:8001/health) and [API docs](http://127.0.0.1:8001/docs). The default database is `backend/reviewpulse.db`. Set `REVIEWPULSE_DB` to a new file for a fresh run. Existing cards are preserved.

2. Start the frontend in a second terminal.

```bash
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 npm run dev -- --hostname 127.0.0.1 --port 3001
```

Open [Board](http://127.0.0.1:3001/board), [Reviews](http://127.0.0.1:3001/reviews) and [Analytics](http://127.0.0.1:3001/analytics). The API base defaults to port 8000 when omitted. Set it **before building** for production mode. The server accepts loopback browser origins on ports 3000 and 3001.

3. Keep credentials private.

The command above sets an empty key to disable live inference. New databases start with no analyses or tasks. Without a key, Analyze Reviews returns 503 and queues the reviews. A retry also needs credentials. To enable a separately approved live run, configure `GEMINI_API_KEY` in the backend environment or an ignored root `.env`, restart without the empty override and use the Board action once. Only the API base belongs in frontend configuration. Model selection currently uses `MODEL_NAMES` in the analyzer. The starter's `GEMINI_MODEL` placeholder has no effect. Never commit secrets.

## Backend runtime and backup

SQLite is the default. Use `DATABASE_URL=postgresql+psycopg://…` with PostgreSQL 14 or later for deployment. Configure a shared `REVIEWPULSE_JWT_SECRET` of at least 32 bytes across API processes. Set `REVIEWPULSE_SEED_DEMO=0` for a clean local database. Relational databases from `dev` receive additive tables on startup. Back up earlier non-relational databases before converting them to the relational schema.

APScheduler queues enabled App Store projects once per UTC hour, retries scheduling busy projects every five minutes within that hour, and recovers imported or pending reviews even when a project's storefront sync is disabled. Workers poll durable jobs every three seconds. Set `REVIEWPULSE_APP_STORE_COUNTRY` to a two-letter storefront code such as `us` or `tr`. Set `REVIEWPULSE_SCHEDULER=0` on API workers that should leave execution to another instance. Keep the scheduler enabled on at least one instance. PostgreSQL workers coordinate via advisory locks. SQLite workers must share the same local database and its `.locks` directory on a filesystem that supports POSIX file locking.

To manage Gemini credentials through the admin API, generate a Fernet key with `python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'` and store it as `REVIEWPULSE_SETTINGS_KEY` in the backend secret store. Share it across workers and include it in the recovery procedure. A configured encrypted key takes precedence over `GEMINI_API_KEY`. Grant the Administrator role to an existing active account with `python -m backend.admin user@example.org` after startup. Use HTTPS between clients and the deployed API. Set `REVIEWPULSE_CORS_ORIGINS` to the comma-separated HTTPS frontend origins when deploying across origins.

SQLite takes a daily online snapshot in `backups/` beside the database. Configure `REVIEWPULSE_BACKUP_DIR` to back up to a private durable volume. PostgreSQL requires this setting and compatible `pg_dump` and `pg_restore` binaries on the worker. The scheduler checks for the day's snapshot at startup and every 15 minutes. Store recovery copies and the settings encryption key separately. Run a restore against an isolated target and verify project data before switching database traffic.

```bash
python -m backend.services.backup backup /path/to/private-backups
python -m backend.services.backup restore /path/to/private-backups/reviewpulse-YYYY-MM-DD.sqlite3 /path/to/fresh.sqlite3
python -m backend.services.backup restore /path/to/private-backups/reviewpulse-YYYY-MM-DD.dump 'postgresql://user@host/fresh_db'
```

Create the empty PostgreSQL target before restoring. The PostgreSQL restore runs in one transaction. To run the integration suite against PostgreSQL, set `REVIEWPULSE_TEST_POSTGRES_URL` to a dedicated test server connection with permission to create and drop temporary databases, then run `python -m pytest -q backend/tests/test_backend_integration.py`. See the [backend HTTP contracts](API_CONTRACT.md#project-scoped-backend-integration).

## 🧪 Offline checks

```bash
python -m compileall -q backend
python -m pytest -q
python -m coverage run -m pytest -q
python -m coverage report
python -m backend.evaluate_ai
```

Use the [browser test instructions](TEST_REPORT.md) for the isolated mock provider and a production frontend build. Direct live scripts, benchmarking and the evaluation live-output flag can spend provider quota.

---

## 🌿 Branching Workflow & Contribution Guidelines

To maintain high code quality, this project strictly adheres to a branch-based workflow:

- `main`: **Production-ready code only.** Contains thoroughly tested and stable releases.
- `dev`: **Active integration branch.** All completed features are merged here first for testing.
- `feature/<name>`: **Individual development branches** (`feature/ai-analysis`, `feature/backend`, `feature/frontend`).

⚠️ **Important Rules:**
1. Direct pushes to the `main` and `dev` branches are **strictly prohibited**.
2. All code contributions must be submitted via Pull Requests (PR).
3. Every PR requires a thorough review and approval from at least one other team member before merging.

---

## 👥 Team
- **Product & AI Lead:** Eylül Zeynep Kul
- **Backend Developer:** Ömer Utku Büyükkılıç
- **Frontend Developer:** Burak Zeki

## ReviewPulse interface

The team reused existing UI components, hooks, theme and configuration for ReviewPulse. All model calls run on the backend. See [third-party notices](THIRD_PARTY_NOTICES.md) for UI sources and terms.

*This project is being developed as part of the Software Development Plan (SDP) assignment.*
