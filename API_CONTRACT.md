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

## Project-scoped backend integration

Project routes use `/api/projects/{project_id}` as the base path. Registered active users send a Bearer token. Project owners can change project data, manage members, import reviews, queue analysis, correct categories and edit or delete tasks. Project members can read project data, create tasks and move cards. Global administrators have separate permissions and need project membership to access project data.

| Method and path | Access | Request and result |
|---|---|---|
| `GET /api/auth/me` | Active user | Current user with `id`, `email`, `active` and `is_admin` |
| `GET`, `POST /api/projects` | Active user | Membership list or create a project from `name`, `app_id` and optional `auto_import`. The server checks the App Store ID in the configured storefront. |
| `GET`, `PATCH`, `DELETE /` | Member to read, owner to write | Project details, rename or change `auto_import`, and cascade deletion |
| `GET`, `POST /members`, `DELETE /members/{user_id}` | Member to read, owner to write | Member roster, add a registered email as Owner or Developer, or remove another member |
| `POST /reviews/upload` | Owner | Multipart `file`, CSV or a JSON array, up to 10 MB. HTTP 202 with `job_id`, `imported`, `updated` and `skipped`. |
| `POST /reviews/import` | Owner | Queue a fetch from the public Apple RSS feed. HTTP 202 with `job_id`. |
| `POST /analysis` | Owner | Queue incremental analysis and recovery, or request a background full refresh with `?mode=full`. HTTP 202 with `job_id`. |
| `GET /jobs`, `GET /jobs/{job_id}` | Member | Recent jobs or one job. Includes `status`, timestamps, `processed`, import counts, `error` and `feed_error`. |
| `GET /reviews` | Member | Existing ID-ordered response without filters. Optional `rating` (repeat for multiple values), `category`, `sentiment`, `start_date`, `end_date`, `app_version`, `page` and `page_size` enable date-descending pagination. |
| `PATCH /reviews/{review_id}/analysis/category` | Owner | Body with `category`. Returns `Analysis` with `user_edited` set. |
| `GET`, `POST /tasks` | Member | List or create tasks. List filters are `category`, `priority`, `assignee_id` and `search`. |
| `GET`, `PATCH`, `DELETE /tasks/{task_id}` | Member to read, owner to write | Read, edit fields, assign an active project member, set or clear a `YYYY-MM-DD` deadline, or delete the card. |
| `GET /tasks/{task_id}/reviews`, `GET /tasks/export.csv` | Member | Ordered original source reviews, or CSV with the same filters as the task list |
| `GET`, `POST /tasks/{task_id}/notes` | Member | Read the latest 100 task notes or add a note with `text` (1–2,000 characters). |
| `GET /analytics` | Member | `start_date` and `end_date` are optional. Returns processed count, category counts, negative ratio, average rating, top clusters, weekly sentiment and ratings by version. |
| `GET /api/admin/users`, `PATCH /api/admin/users/{user_id}` | Administrator | Account list and activation or deactivation. Send `active` as a boolean. |
| `GET`, `PUT /api/admin/gemini-key` | Administrator | Read the key source or rotate with a body containing `key`. The server returns HTTP 204 after storing the encrypted value. |

Upload accepts `rating`, `text` and an ISO date or timestamp. Optional fields include `title`, `app_version`, `country`, `source`, `external_id` or `id`, and an import-only alias (`reviewer_nickname`, `nickname`, `userName`, or `author`). Rating must be an integer from 1 through 5. Rows with missing text, invalid fields, or unchanged duplicates count as skipped. Without a source ID, the normalized rating, title, text and date identify identical uploads. Supply a stable source ID to update an earlier review. An upload marked `source=app_store` with the Apple review ID can match the same review from the feed. Omitted optional fields retain their previous values on updates. If a known nickname is missing, edits to its title or text are skipped so the original mask remains valid. Authorized project members can read original review text. The nickname field is excluded from HTTP responses and Gemini input uses the AI privacy hook.

Poll `GET /jobs/{job_id}` after a 202. Job statuses are `queued`, `running`, `success`, `pending` and `failed`. A job can report a `feed_error` and still recover previously stored reviews. Refresh reviews, analyses, pending IDs, tasks and analytics on terminal statuses. The upload frontend must send `FormData` and let the browser set the multipart boundary. Handle 204 without parsing JSON. HTTP 409 during another project operation can be retried after the job finishes. For a changed snapshot use `POST /analysis` to recover incrementally. The existing synchronous `/analyze`, `/analyses/retry` and task `/status` endpoints retain their contracts.

Deleting a task keeps its reviews. Deleting an AI task suppresses the same category and evidence set in later publications. New evidence can qualify for a new task. Manual task title, description, category and priority overrides stay visible after AI reconciliation. Assignments, deadlines and board status remain editable. See [runtime and backup](README.md#backend-runtime-and-backup) and [AI service contracts](AI_INTEGRATION.md).
