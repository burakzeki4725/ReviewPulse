# 🚀 ReviewPulse

**An Autonomous AI Assistant for App Store Review Analysis & Task Assignment**

ReviewPulse collects App Store reviews, analyzes them with Google Gemini, groups similar complaints and turns recurring problems into prioritized Kanban tasks for the development team.

---

## ✨ Key Features
- **Review collection:** recent reviews are fetched from the App Store every hour, or imported from a CSV or JSON file (up to 10 MB).
- **AI analysis:** Gemini assigns a category, a sentiment with a score, and a possible root cause. Reviews without enough evidence do not produce tasks.
- **Task generation:** at least three related reviews become one prioritized task. Each task links back to the reviews behind it.
- **Kanban board:** drag cards between To Do, In Progress and Resolved, filter them, set an assignee and a deadline, and add, edit or delete tasks by hand.
- **Analytics:** category, sentiment, rating and daily trend charts.
- **Accounts and projects:** registration, sign-in, several projects per user, and Owner and Developer roles.

## 🛠️ Tech Stack
- **Backend:** Python, FastAPI, SQLAlchemy, APScheduler
- **Frontend:** Next.js (React, TypeScript, Tailwind CSS), Recharts, @hello-pangea/dnd
- **AI / LLM:** Google Gemini API, called only from the backend
- **Database:** SQLite for local development, PostgreSQL 14+ for deployment

## 📁 Project Structure
```
backend/              FastAPI app: routes, models, authentication, tests
backend/services/     Review import, AI analysis, clustering, tasks, jobs, backup
frontend/app/         Pages: board, reviews, analytics
frontend/components/  Board, reviews, analytics and shared UI components
frontend/lib/         API client, shared types, data loading
data/                 20 synthetic sample reviews and an evaluation dataset
tests/                D4 acceptance checks and Locust load tests
```

---

## 💻 Setup

Requirements: Python 3.10+ and Node.js 20.9+ (22 or newer recommended).

```bash
git clone https://github.com/burakzeki4725/ReviewPulse.git
cd ReviewPulse
git checkout dev
```

**1. Backend** (first terminal, in the project root)

Windows (Command Prompt):
```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --port 8000
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --port 8000
```

Wait for `Uvicorn running on http://127.0.0.1:8000`. The API documentation is at http://127.0.0.1:8000/docs.

**2. Frontend** (second terminal)

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000.

**3. First use**

1. Choose **Create an account**. Passwords need at least 8 characters with a letter and a digit.
2. Choose **New project** and enter the numeric ID from the app's App Store link, for example `apps.apple.com/…/id310633997` → `310633997`. The ID must belong to a real app in the configured storefront.
3. Recent App Store reviews arrive automatically within a few minutes. To use the sample data, upload `data/sample_reviews.csv` on the **Reviews** page.
4. With a Gemini key configured, choose **Analyze Reviews** on the **Board**.

### Environment variables

Copy `.env.example` to `.env` in the project root and restart the backend after any change. Never commit `.env`.

| Variable | Purpose | Default |
| --- | --- | --- |
| `GEMINI_API_KEY` | Enables AI analysis. Without it, reviews are saved but wait for analysis. | empty |
| `REVIEWPULSE_APP_STORE_COUNTRY` | Two-letter storefront to read reviews from | `us` |
| `REVIEWPULSE_DEMO_PASSWORD` | Set before the first start to sign in to the seeded demo project as `pm@reviewpulse.local` | empty |
| `NEXT_PUBLIC_API_URL` | API address for the frontend, in `frontend/.env.local`. Set it before `npm run build`. | `http://127.0.0.1:8000` |

> **Quota:** new projects import App Store reviews automatically, and imported reviews are analyzed as soon as a key is configured. A popular app can bring in hundreds of reviews.

---

## 🖥️ Frontend

| Page | What it does |
| --- | --- |
| **Board** `/board` | Runs the analysis, retries pending reviews, and shows tasks on a drag-and-drop board. **Add task** creates a card by hand. The board filters by category, priority, assignee and text, and **Export CSV** downloads the matching tasks. Selecting a card opens its source reviews, assignee and deadline, with edit and delete for owners. |
| **Reviews** `/reviews` | Searchable, filterable table with 50 reviews per page, file upload, **Fetch from App Store** for an immediate import, and manual category correction. Corrected rows are marked **Edited** and survive re-analysis. |
| **Analytics** `/analytics` | For a chosen date range: summary figures, the top three recurring problems, weekly sentiment, ratings by app version, and category, sentiment, rating and daily charts. |
| **Administration** `/admin` | Gemini key replacement and account deactivation. Visible to administrators only. |

The bar above every page switches between projects and creates new ones. **Project settings** lists the members and lets owners add or remove registered teammates, rename the project, turn the hourly import on or off, and delete the project. Uploading files, running the analysis, correcting categories and editing or deleting tasks require the **Owner** role. Every member can add and move cards.

Where to make changes:

- `lib/api.ts` is the only file that calls the backend. Pages use its functions instead of `fetch`.
- `lib/types.ts` mirrors `backend/schemas.py`. Change both in the same pull request.
- `lib/use-data.ts` handles loading, errors and refreshing open pages.

To open the Administration page, grant the role to a registered account while the backend's virtual environment is active, then reload the page:

```bash
python -m backend.admin user@example.org
```

Saving a Gemini key there also needs `REVIEWPULSE_SETTINGS_KEY`, described in the next section.

Code check and production build:

```bash
cd frontend
npm run lint
npm run build
npm start
```

---

## Backend runtime and backup

SQLite is the default. Use `DATABASE_URL=postgresql+psycopg://…` with PostgreSQL 14 or later for deployment. Configure a shared `REVIEWPULSE_JWT_SECRET` of at least 32 bytes across API processes. Set `REVIEWPULSE_SEED_DEMO=0` for a clean local database. Relational databases from `dev` receive additive tables on startup. Back up earlier non-relational databases before converting them to the relational schema.

APScheduler queues enabled App Store projects once per UTC hour, retries scheduling busy projects every five minutes within that hour, and recovers imported or pending reviews even when a project's storefront sync is disabled. Workers poll durable jobs every three seconds. Set `REVIEWPULSE_APP_STORE_COUNTRY` to a two-letter storefront code such as `us` or `tr`. Set `REVIEWPULSE_SCHEDULER=0` on API workers that should leave execution to another instance. Keep the scheduler enabled on at least one instance. PostgreSQL workers coordinate via advisory locks. SQLite workers must share the same local database and its `.locks` directory on a local filesystem. Windows, macOS and Linux are supported.

To manage Gemini credentials through the admin API, generate a Fernet key with `python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'` and store it as `REVIEWPULSE_SETTINGS_KEY` in the backend secret store. Share it across workers and include it in the recovery procedure. A configured encrypted key takes precedence over `GEMINI_API_KEY`. Grant the Administrator role to an existing active account with `python -m backend.admin user@example.org` after startup. Use HTTPS between clients and the deployed API. Set `REVIEWPULSE_CORS_ORIGINS` to the comma-separated HTTPS frontend origins when deploying across origins.

SQLite takes a daily online snapshot in `backups/` beside the database. Configure `REVIEWPULSE_BACKUP_DIR` to back up to a private durable volume. PostgreSQL requires this setting and compatible `pg_dump` and `pg_restore` binaries on the worker. The scheduler checks for the day's snapshot at startup and every 15 minutes. Store recovery copies and the settings encryption key separately. Run a restore against an isolated target and verify project data before switching database traffic.

```bash
python -m backend.services.backup backup /path/to/private-backups
python -m backend.services.backup restore /path/to/private-backups/reviewpulse-YYYY-MM-DD.sqlite3 /path/to/fresh.sqlite3
python -m backend.services.backup restore /path/to/private-backups/reviewpulse-YYYY-MM-DD.dump 'postgresql://user@host/fresh_db'
```

Create the empty PostgreSQL target before restoring. The PostgreSQL restore runs in one transaction. To run the integration suite against PostgreSQL, set `REVIEWPULSE_TEST_POSTGRES_URL` to a dedicated test server connection with permission to create and drop temporary databases, then run `python -m pytest -q backend/tests/test_backend_integration.py`. See the [backend HTTP contracts](API_CONTRACT.md#project-scoped-backend-integration).

## 🧪 Offline checks

Run these in the activated virtual environment. They do not use Gemini quota.

```bash
python -m pip install -r backend/requirements-dev.txt
python -m compileall -q backend
python -m pytest -q
python -m coverage run -m pytest -q
python -m coverage report
python -m backend.evaluate_ai
```

The browser test and load test are described in the [D4 validation guide](tests/d4/README.md). Live scripts, benchmarking and the evaluation live-output flag can spend provider quota.

## 📚 Documentation

- [API contract](API_CONTRACT.md) and [AI integration guide](AI_INTEGRATION.md)
- [AI final report](AI_FINAL_REPORT.md), [accuracy](ACCURACY_REPORT.md) and [performance](PERFORMANCE_REPORT.md)
- [D4 test plan](tests/d4/PLAN.md) and [requirements review](REQUIREMENTS_REVIEW.md)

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

## 🙏 Credits

The interface reuses components, theme and configuration from [DothTrack](https://github.com/bedirhangull/dothtrack-task-managment), and components from shadcn/ui and Aceternity UI. See [third-party notices](THIRD_PARTY_NOTICES.md) for the files and terms.

*This project is being developed as part of the Software Development Plan (SDP) assignment.*
