# 🚀 ReviewPulse

**An Autonomous AI Assistant for App Store Review Analysis & Task Assignment**

ReviewPulse is an intelligent pipeline designed to bridge the gap between user feedback and development teams. By leveraging Large Language Models (LLMs) to analyze thousands of App Store reviews, it automatically extracts critical software bugs, UI/UX complaints, and payment issues, seamlessly converting them into actionable tasks on a Kanban board.

---

## ✨ Key Features
- **🧠 AI-Powered Analysis:** Utilizes the Google Gemini API to categorize reviews (Crash/Bug, UX/UI, Billing/Subscription, Feature Request, Other).
- **📊 Sentiment & Root Cause Extraction:** Analyzes the emotional tone of reviews and identifies the underlying technical root causes of user complaints.
- **⚙️ Automated Task Generation:** Clusters similar reviews and automatically generates prioritized Kanban task cards for developers.
- **📋 Interactive Kanban Board:** A built-in, drag-and-drop dashboard to efficiently track task statuses (To Do, In Progress, Resolved).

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
data/               Synthetic sample reviews and tasks
TEAM_PLAN.md        Who owns which files and the 10-day plan
API_CONTRACT.md     Data formats shared by frontend, backend and AI modules
```

> **Current status (v0.1 starter):** local demo only. No authentication yet, sample data is synthetic, and the AI modules are not implemented. Do not upload real user data or expose the server to the internet.

---

## 💻 Setup and Local Installation

Requirements: Python 3.10+ and Node.js 22.

1. Clone the repository:
```bash
git clone https://github.com/burakzeki4725/ReviewPulse.git
cd ReviewPulse
```

2. Run the backend (terminal 1, in the project root):
```bash
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell:
.venv\Scripts\Activate.ps1

python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
API docs: http://127.0.0.1:8000/docs · health check: http://127.0.0.1:8000/health

3. Run the frontend (terminal 2, in the project root):
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:3000. Move a card, refresh the page: the status is kept in SQLite. To reset the demo, stop the backend and delete `backend/reviewpulse.db`.

4. Environment variables: copy `.env.example` to `.env` and fill in your own values. The Gemini API key is used **only by the backend**. Never commit `.env` files or keys.

## 🧪 Tests
```bash
python -m pytest -q backend/tests      # backend, with the venv active
cd frontend && npm run build           # frontend build check
```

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
Parts of the frontend UI (`frontend/components/ui`, `hooks`, `globals.css`, `lib/utils.ts` and project configuration) are reused from [DothTrack](https://github.com/bedirhangull/dothtrack-task-managment) (commit 54c7693). Its Supabase and browser-side Gemini integrations were not included.

*This project is being developed as part of the Software Development Plan (SDP) assignment.*
