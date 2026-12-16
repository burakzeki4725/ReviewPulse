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

> **Local demo only.** Project 1 uses synthetic data and has no authentication. Keep both servers on loopback. Do not upload real reviews or expose the app publicly. See the [final validation](FINAL_VALIDATION.md), [integration guide](INTEGRATION_GUIDE.md), [test results](TEST_REPORT.md), [accuracy report](ACCURACY_REPORT.md) and [requirements review](REQUIREMENTS_REVIEW.md).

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
