> **D4 integration update · 16 December 2026.** Use the [current validation and sign-in guide](tests/d4/README.md). The earlier snapshot below predates the fixes.

## Integrated API changes

POST /api/auth/register and POST /api/auth/login return a 24-hour bearer JWT. All other operations require the Authorization header, including health. The registered user starts without access to other projects. GET /api/projects lists memberships and POST /api/projects makes the creator an owner. POST /api/projects/{project_id}/members adds a registered user as Owner or Developer. Only owners may invite members, analyze or retry. Members may read results and work on cards. Project IDs in the prior routes are now path parameters.

POST /api/projects/{project_id}/tasks accepts an optional review_ids list. Distinct positive IDs must all belong to this project. A linked card resolves its cluster and preserves evidence on reread. A manual card may have no links. Duplicate or malformed IDs return 422, invalid project-scoped references return 409, and another project's task cannot be moved by guessing its ID. The browser still targets project 1.

### Earlier contract


# ReviewPulse API contract

**Local snapshot · 14 December 2026.** The current demo uses JSON, snake_case fields and one literal project ID. The integration base URL is `http://127.0.0.1:8001`. See [FastAPI docs](http://127.0.0.1:8001/docs), [routes](backend/main.py) and [schemas](backend/schemas.py). This local API has no authentication. Do not expose it publicly.

## Implemented routes

| Method | Path | Input and success response |
|---|---|---|
| GET | `/health` | Returns `{"status":"ok","mode":"demo"}`. |
| GET | `/api/projects/1/reviews` | Review array from the sample file. No filters. |
| GET | `/api/projects/1/analyses` | Saved Analysis array ordered by review ID. Includes last-known results for IDs awaiting a refresh. |
| POST | `/api/projects/1/analyze` | No body. Runs the full sample synchronously and returns the summary below. Can spend quota. |
| GET | `/api/projects/1/analyses/pending` | Returns `{"status":"Pending analysis","pending_review_ids":[11,12]}` or the idle object. |
| POST | `/api/projects/1/analyses/retry` | No body. If idle, returns `{"status":"idle","pending_review_ids":[]}` without inference. Otherwise calls the provider only for pending IDs and returns the complete summary after recovery. |
| GET | `/api/projects/1/tasks` | Task array ordered by persistent ID. |
| PATCH | `/api/projects/1/tasks/{task_id}/status` | Body `{"status":"Resolved"}`. Returns the saved Task. |

All successful demo operations return HTTP 200. Calls are synchronous. Board reads tasks and pending IDs, runs full analysis or retry and persists task moves. Reviews and Analytics join reviews and analyses by review ID and exclude pending IDs from current results. Analytics also reads tasks. The browser sends JSON requests from HTTP localhost or 127.0.0.1 on ports 3000 or 3001. Preflight allows GET, POST and PATCH with Content-Type.

### Analysis success object

| Field | Type and meaning |
|---|---|
| status | `success` |
| total_reviews, total_analyses | Integers covering the full successful snapshot, including restored results |
| total_clusters | Integer counting actionable groups, including groups too small for a task |
| total_tasks | Number of matched cards saved in this run, including updated cards |
| analyses | Analysis array in input order |
| clusters | Array of arrays of review IDs |
| tasks | Saved cards for matching groups. Fetch the board to see all persisted cards. |

### Data types

- **Review** has integer id, rating 1–5, nonempty text and date string. Title, app_version and country default to empty strings. Source defaults to sample. Import-only reviewer_nickname accepts nickname or userName as aliases and is excluded from serialized output. Original review text is still sensitive.
- **Analysis** has integer review_id, category, sentiment, score in [−1, 1] and root_cause up to 200 characters. Allowed categories are Crash/Bug, UX/UI, Billing/Subscription, Feature Request and Other. Positive requires a positive score, Neutral zero and Negative a negative score. Use exactly `Not enough information` for insufficient detail and `No issue reported` for non-issue feedback in Other. Both labels are excluded from tasks.
- **Task** has integer id, title, description, category, priority (Critical, Moderate, Low), status (To Do, In Progress, Resolved), review_ids (integer array), nullable assignee_id and nullable due_date string. The current board does not edit the latter two fields.

### Errors and recovery

| HTTP | Local behavior | Client action |
|---|---|---|
| 404 | Unknown task ID | Reload tasks and check the ID. |
| 409 | Run in progress, changed or incomplete retry snapshot, or ambiguous task merge | Wait for a running job. Refresh changed input with an explicit full run. Resolve ambiguous cards before retrying. |
| 422 | Invalid status, body or typed path parameter | Correct the field indicated by FastAPI. |
| 503 | Inference incomplete, provider unavailable or key missing | Check the pending list. Verify backend configuration, then explicitly retry later. No provider error text or secret is returned. |

A partially successful run writes completed analyses and pending IDs together. The board is rebuilt after a complete run. The previous board remains visible while reviews are pending. There is no automatic polling, durable distributed lock or automatic hourly retry. An ambiguous cluster match returns 409 and rolls back the publication, including analyses, tasks and pending cleanup. See [integration guide](INTEGRATION_GUIDE.md).

## Proposed team API · subject to agreement

These are retained from the starter contract and design. Teammates' additional implementations are unverified here.

| Method | Proposed path | Purpose |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | Email and password, session token |
| GET, POST | `/api/projects` | List and create projects |
| POST | `/api/projects/{id}/reviews/upload` | Multipart CSV or JSON |
| POST | `/api/projects/{id}/reviews/import` | App Store import job |
| GET | `/api/projects/{id}/jobs/{job_id}` | Check job status |
| GET | `/api/projects/{id}/reviews` | Filters and pagination |
| POST | `/api/projects/{id}/analysis` | Proposed background analysis path |
| GET, POST | `/api/projects/{id}/tasks` | List and create tasks |
| PATCH, DELETE | `/api/projects/{id}/tasks/{task_id}` | Edit or delete a task |
| GET | `/api/projects/{id}/analytics` | Distribution and trends |

Proposed protected requests use Bearer JWT with server-side membership and role checks, 401/403 errors and project-scoped data. The design suggests 202 with job_id and later polling. Agree on project_id, cluster_id, analysis status, user overrides, deletion, evidence, member and admin interfaces before migrating. Existing service functions are operational. See [service boundaries](INTEGRATION_GUIDE.md).
