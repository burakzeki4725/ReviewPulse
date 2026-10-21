# 🚀 ReviewPulse

**An Autonomous AI Assistant for App Store Review Analysis & Task Assignment**

ReviewPulse is an intelligent pipeline designed to bridge the gap between user feedback and development teams. By leveraging Large Language Models (LLMs) to analyze thousands of App Store reviews, it automatically extracts critical software bugs, UI/UX complaints, and payment issues, seamlessly converting them into actionable tasks on a Kanban board.

---

## ✨ Key Features
- **🧠 AI-Powered Analysis:** Utilizes the Google Gemini API to categorize reviews (Crash/Bug, UI/UX, Payment, Feature Request).
- **📊 Sentiment & Root Cause Extraction:** Analyzes the emotional tone of reviews and identifies the underlying technical root causes of user complaints.
- **⚙️ Automated Task Generation:** Clusters similar reviews and automatically generates prioritized Kanban task cards for developers.
- **📋 Interactive Kanban Board:** A built-in, drag-and-drop dashboard to efficiently track task statuses (To Do, In Progress, Resolved).

## 🛠️ Tech Stack
- **Backend:** Python, FastAPI
- **Frontend:** React.js (or Next.js)
- **AI / LLM:** Google Gemini API
- **Database:** SQLite / PostgreSQL

---

## 💻 Setup and Local Installation

1. Clone the repository:
`git clone https://github.com/burakzeki4725/ReviewPulse.git`
`cd ReviewPulse`

2. Install dependencies:
`pip install -r requirements.txt`

3. Configure Environment Variables (Create a .env file in the root directory):
`GEMINI_API_KEY=your_google_gemini_api_key_here`

4. Run the local server:
`uvicorn main:app --reload`

---

## 🌿 Branching Workflow & Contribution Guidelines

To maintain high code quality, this project strictly adheres to a branch-based workflow:

- `main`: **Production-ready code only.** Contains thoroughly tested and stable releases.
- `dev`: **Active integration branch.** All completed features are merged here first for testing.
- `feature/<name>`: **Individual development branches** (e.g., `feature/llm-analysis`).

⚠️ **Important Rules:**
1. Direct pushes to the `main` and `dev` branches are **strictly prohibited**.
2. All code contributions must be submitted via Pull Requests (PR).
3. Every PR requires a thorough review and approval from at least one other team member before merging.

---

## 👥 Team
- **Product & AI Lead:** [Insert Name Here]
- **Backend Developer:** [Insert Name Here]
- **Frontend Developer:** [Insert Name Here]

*This project is being developed as part of the Software Development Plan (SDP) assignment.*
