# Integration guide

## Implemented on feature/ai-analysis

The branch starts from dev `a4ef4b9`. The existing App Router redirect, shell, sidebar, team policy and reused ReviewPulse components remain in place. See [setup](README.md), [routes](API_CONTRACT.md), [regression evidence](TEST_REPORT.md) and [ownership](TEAM_PLAN.md).

- [Board](frontend/app/%28app%29/board/page.tsx) loads tasks and pending IDs. Analyze Reviews processes all 20 samples. Retry Pending Reviews submits only outstanding IDs. The summary describes cards saved by that run. The board itself lists every persisted card, including older cards. A reload reads saved tasks and queue state. Per-run totals are transient.
- [Reviews](frontend/app/%28app%29/reviews/page.tsx) joins by review ID and displays category, sentiment, score and possible cause. Unknown results show as unprocessed. [Analytics](frontend/app/%28app%29/analytics/page.tsx) uses the full review set for rating, current analyses for sentiment and category, and persisted cards for open critical tasks. An empty denominator displays a dash.
- [API client](frontend/lib/api.ts) uses actual endpoints. [Data loading](frontend/lib/use-data.ts) refreshes the active view after success, idle or failure, even if the user navigated within the app. Subsequent page visits load fresh data. No polling or cross-tab synchronization runs in this demo.
- The test-only mock provider runs in a separate temporary database. The normal application has no synthetic analysis fallback. Only the 20 demo reviews are application inputs. The 30-case evaluation fixture is separate.

## NFR-30 · Completed on the 30-case synthetic set

The [human evaluation](ACCURACY_REPORT.md) used ChatGPT assistance. All 30 judgments exactly matched their review IDs and saved prediction texts. There were 30 correct, zero incorrect and zero invented claims. Human accuracy was 100.00% against an 85% target. Automated keyword checks passed 20/21, exact evidence labels 9/9 and the combined proxy 29/30. The finding is limited to this run. No independent second review was performed or specified by D2 §4.7. Keep these local records separate from the application database and the 20-review smoke test.

## Validation handoff · 14 December 2026

- The [validation report](TEST_REPORT.md) records the final build, package audit and single authorized live action. The validated workspace held 20 saved analyses, seven clusters and four cards. A fresh checkout starts with no saved analyses or tasks. View existing data with GET requests. Analyze Reviews spends quota and reprocesses the full set.
- Review 10 has 0.384900 similarity to IDs 11–13, below the 0.40 cutoff. Retain both paraphrases in future offline checks. No clustering rule was changed.
- The approved feature patch pins Next.js 15.5.29 with scoped PostCSS 8.5.35 and sharp 0.35.6 overrides. Use npm ci with the matching lockfile. Resolve incoming dependency differences with Burak. Verify builds and browser tests before removing an override.
- Remote heads remain dev `a4ef4b9` and main `80c552f`. Pull refs 1–4 are unchanged. No new team code was available for comparison. The shared files below remain potential overlap points. No merge was attempted.
- The [scoring instructions](ACCURACY_REPORT.md) use the synthetic dataset, saved predictions, submitted judgments and metrics. They run offline. Keep credentials, databases, detailed run logs and any new evaluation exports outside Git.

## Temporary backend adapter

[FastAPI](backend/main.py) exposes eight synchronous routes under the local contract. [SQLite](backend/database.py) owns the SQL, including queue replacement and atomic publication. A new database starts without a task seed. Original starter databases may contain a preexisting card. Select a fresh database path for the demo. The project is fixed to 1, there is no authentication, and one process owns the analysis lock. This adapter has no automatic scheduler or background worker.

## Eylül · AI service boundary

| Entry point | Contract |
|---|---|
| `review_analyzer.analyze_reviews(reviews)` | Returns a list of Analysis objects in input order. On batch exhaustion raises IncompleteAnalysis containing completed and failed_ids. Does not write to the database. |
| `clustering.cluster_reviews(analyses)` | Returns actionable groups of review IDs. No grouping from either evidence placeholder. |
| `task_generator.generate_tasks(reviews, analyses, clusters)` | Returns deterministic tasks with provisional IDs. The database assigns persistent IDs. |
| `pipeline.build_results(reviews, analyses)` | Rebuilds groups and cards using a complete snapshot with no provider call. |
| `pending.run_project_analysis(reviews, retry_only=True)` | Local scheduler integration point. Reuses successful analyses and retries only pending IDs. Returns idle when none remain. |
| `pending.pending_ids()` | Reads pending review IDs. No inference. |

Use `backend.services` as the module prefix. A full call uses retry_only=False. Do not call both the full endpoint and the service for the same job.

### Failure and retry behavior

The batch size is 10 and the worker limit is 2. Each batch gets one initial request plus at most three retries across all models. The SDK has one attempt per call. Network errors, timeouts, malformed responses and transient provider errors consume the same budget. Backoff is 2, 4, then 8 seconds. A 404 advances to the next model and stops when none remain. A 429 advances where possible. Permanent errors stop the current batch without automatic repetition.

On partial failure, the local service atomically upserts completed analyses and replaces the pending ID list for the current snapshot. A pending row holds an ID and a digest of the ordered, serialized review snapshot. All three tables are initialized at application startup. There is no copied raw review text in that table. Persisted analyses may still contain the last successful version of an ID now pending. Treat the pending list as authoritative for freshness.

The old board stays available during recovery. Only a complete snapshot generates tasks. An unchanged retry combines prior successes with new results and clears pending IDs after task persistence. A changed snapshot or missing successful result produces HTTP 409. An explicit full run is needed in that case. A local lock rejects overlapping analysis within one process. This does not provide distributed locking or crash recovery for a process killed during inference.

## Blocked on Ömer’s latest backend · Not Verified

1. Bind analysis state to persistent project-scoped review IDs and source revisions. The current demo treats one file as the entire project. Never reuse its global pending replacement across tenants. Enforce membership before every read, retry and status update.
2. For scheduled jobs, load an authorized snapshot, claim pending work transactionally, invoke the analysis service and persist successes plus failed IDs. Introduce bounded delayed retries and record last failure time and sanitized reason. Pause on bad credentials until corrected. Avoid resubmitting previous successes. The current local API does not schedule jobs.
3. Preserve user-edited categories on upsert and resolve stable cluster identity before changing tasks. Define split, merge and overlap semantics. Current retries preserve exact matches and unambiguous expansions only.
4. Map reviewer names to the input-only reviewer_nickname field before analysis. Verify the field is excluded from serialized responses. Contact and nickname pattern masking is partial and cannot infer all personal data. Do not log raw prompts or keys.
5. The existing SQLite tables use analysis and task JSON plus pending rows. They lack a project foreign key. Add a project deletion transaction covering reviews, analysis results, pending jobs, cluster links, tasks and membership. Cancel in-flight writes, define backup retention and test against a second project. No deletion was attempted on the local database.
6. Coordinate new protected routes, job IDs and 202 responses with the frontend. The current synchronous endpoint remains available for compatibility. Verify authorization and failure paths with temporary databases.

## Blocked on Burak’s latest UI · Not Verified

Compare the incoming board with the analysis controls before merging. Keep status persistence, summary, loading, error, empty and retry states. Preserve pending exclusion when adding filters or pagination. When job APIs arrive, distinguish accepted jobs from completed analyses, poll the selected project and refresh after terminal states. Check login, project selection and session propagation with Ömer.

Verify original review excerpts and metadata by authorized IDs, cluster details, manual task management, drag and keyboard interaction, assignment, deadlines and date-filtered analytics. The UI still displays linked counts. Preserve the empty state when no task qualifies.

## UC-02 decision · deterministic templates retained

D2 UC-02 and D3 p. 9 describe asking Gemini for a grounded title and description. The current decision is to **keep the template**. It is reproducible, costs no additional requests and keeps generation independent of provider outages. The first eligible analysis supplies the cause. FR-17's threshold is implemented, while the literal provider step in UC-02 remains a design difference.

If the team later approves the literal flow, select only genuinely new eligible clusters after stable-ID lookup. Send one size-limited batch of sanitized evidence summaries with opaque cluster IDs. Request only a title and description per ID. Validate ID coverage, grounding, length and privacy. Fall back per rejected or missing item, timeout or quota failure to the existing template. Keep priority, state, assignee, dates and links deterministic. Cache accepted text by project, cluster and evidence revision. Review mock success, invalid output, cost and failure tests before enabling any real call.

## Integration acceptance

Re-run the [offline suite](TEST_REPORT.md) against a disposable database after adapting the incoming code. Then verify membership, two projects, import deduplication, a mixed batch outage, restart, pending-only recovery, stable links and the previous board status. Add a scheduled retry and project deletion test once the backend supports them. Keep real evaluations and benchmarks separate and quota-approved. Review AI-assisted changes and retain peer approval before merging.

## Comparison checklist for incoming work · 14 December 2026

The files in the middle column exist in this snapshot. The incoming items describe responsibilities to locate. Their filenames, availability and behavior are **Not Verified** until the team supplies them. Compare separate copies before replacing any file. Keep local secrets, build products, dependencies, SQLite databases and backups out of the exchange. Ask for a sanitized configuration example, migration history, API schema and test instructions.

| Compare first | Local files | Incoming counterpart to locate | Decision or acceptance check |
|---|---|---|---|
| Ömer + Eylül · schema | [schemas.py](backend/schemas.py), [evidence.py](backend/services/evidence.py), [review_analyzer.py](backend/services/review_analyzer.py) | Review, analysis, task, user and membership models plus serializers | Map the persistent internal review ID separately from an external store ID. Check string vs integer IDs, dates, defaults, nullability, aliases, field lengths and exact enum values. |
| Ömer · storage | [database.py](backend/database.py), [pending.py](backend/services/pending.py), [main.py](backend/main.py) | ORM models, schema migrations, session management, database initialization and import deduplication | Compare keys, foreign keys, uniqueness, deletion and transaction boundaries. Test against a disposable database. Keep demo seed loading away from the team database. |
| Ömer + Eylül · job lifecycle | [pipeline.py](backend/services/pipeline.py), [pending.py](backend/services/pending.py), [review_analyzer.py](backend/services/review_analyzer.py) | Import routes, workers, scheduled jobs, startup/shutdown hooks and retry store | Agree who starts the job, claims IDs and commits partial results. Verify one owner per run and no duplicate scheduling across workers. |
| Ömer + Burak · endpoints | [main.py](backend/main.py), [API contract](API_CONTRACT.md), [api.ts](frontend/lib/api.ts) | OpenAPI export, router prefixes, auth dependencies, CORS configuration and frontend request wrapper | Compare HTTP method, full path, auth, payload, status and error body for every operation. Reconcile synchronous and job responses before connecting the UI. |
| Eylül + Ömer · task identity | [clustering.py](backend/services/clustering.py), [task_generator.py](backend/services/task_generator.py), [database.py](backend/database.py) | Cluster store, task CRUD and evidence-link tables | Preserve persistent IDs, human edits, assignment and deadlines. Check that a growing cluster updates its existing task and cross-project ID collisions are impossible. |
| Burak · UI | [app routes](frontend/app/%28app%29), [api.ts](frontend/lib/api.ts), [types.ts](frontend/lib/types.ts), [use-data.ts](frontend/lib/use-data.ts), [summary cards](frontend/components/summary-cards.tsx) | Board, task detail, reviews, selected-project state, login, dashboard, loading and error components | Keep the selected project and session through analysis, reload and moves. Check drag, optimistic update rollback, evidence, empty states and stale results after changing projects. |
| All · setup | [backend requirements](backend/requirements.txt), [test requirements](backend/requirements-dev.txt), [package manifest](frontend/package.json), [lockfile](frontend/package-lock.json), [Next config](frontend/next.config.ts), [tsconfig](frontend/tsconfig.json) | Dependency manifests, runtime versions, safe environment variable names, scripts and lockfiles | Reconcile version constraints and regenerate a consistent lockfile only after selecting dependencies. Compare API origin, CORS and database URL without exchanging credentials. |
| All · regression | [conftest.py](backend/conftest.py), [API tests](backend/test_api.py), [pending tests](backend/tests/test_pending.py), [expansion tests](backend/test_cluster_expansion.py), [offline suite](backend/tests), [.coveragerc](.coveragerc) | Teammate fixtures, migration tests, integration tests and frontend test scripts | Check fixture scope before combining suites. The local pytest fixture redirects SQLite and blocks live Gemini clients. Run the merged suite with isolated storage. |

### Conflicts to resolve explicitly

- **Data contracts.** Local Review uses integer id, required text, rating 1–5 and a string date. The analyzer accepts optional nickname metadata for redaction. Local Analysis requires one valid category and a signed score, plus a cause of at most 200 characters. Store pending status separately from the validated successful result. Preserve user corrections. Map date formats and nullable assignee/due fields before displaying them. The TypeScript Task already includes these nullable fields. The demo UI does not edit them.
- **Current storage.** Local tables are demo_tasks(id, payload), review_analyses(review_id, payload) and pending_analysis(review_id, snapshot). The app reads reviews from a JSON fixture. Global pending deletes, unscoped reads, review-ID-only upserts and local max-ID allocation cannot be carried into a multi-project database unchanged. Compare migrations and decide which team storage layer owns each write. Keep successful publication atomic across analyses, tasks and pending cleanup. Re-test interrupted writes and safe resumption.
- **Recovery and scheduling.** The local digest includes the whole ordered review list. Adding or reordering reviews can cause 409. Use an immutable job snapshot or stable per-review revision identifiers for a live feed. The lock is process-local. Separate hourly import from retry work, avoid wrapping the AI service in a second immediate retry loop and confirm that startup reloads cannot launch duplicate schedulers. Persist completed batches before scheduling failures. Confirm authorization again if membership changes.
- **Frontend API.** The current client hard-codes project 1, sends no JWT and expects a task array or final analysis summary. Compare GET reviews, analyses, pending analyses and tasks, POST analyze and pending retry, PATCH task status, and GET health against the incoming API. The proposal uses POST /api/projects/{id}/analysis, while the local client calls POST /api/projects/1/analyze. A 202 job receipt or idle retry must not be interpreted as a final summary. Map paginated responses and distinguish 401/403, 404, 409, 422 and 503. The client keeps the HTTP status and string detail on API errors. Review the selected origin and CORS allowlist together.
- **Data isolation.** Keep [evaluation cases](data/evaluation/synthetic_v1.json) and any local outputs outside import, seed, scheduler and task-generation paths. Never replay these IDs into an application database. Use synthetic fixtures and mocked inference for integration tests.

Suggested order once the code arrives is schema comparison, disposable database migration, API contract comparison, isolated worker recovery, then frontend integration. Verify that a failed batch affects only its own project, that retained tasks survive retries and that changing the selected project cannot reveal earlier results.

## Integration file inventory

Submission relative to dev `a4ef4b9`. A dot marks the repository root. Generated build artifacts and private records are excluded.

| Change | Directory | Files |
|---|---|---|
| Modified | `.` | `.gitignore`, `API_CONTRACT.md`, `README.md` |
| Modified | `backend` | `database.py`, `main.py`, `requirements.txt`, `schemas.py` |
| Modified | `backend/services` | `clustering.py`, `review_analyzer.py`, `task_generator.py` |
| Modified | `backend/tests` | `test_starter.py` |
| Modified | `data` | `sample_reviews.csv`, `sample_reviews.json`, `sample_tasks.json` |
| Modified | `frontend/app/(app)/analytics` | `page.tsx` |
| Modified | `frontend/app/(app)/board` | `page.tsx` |
| Modified | `frontend/app/(app)` | `layout.tsx` |
| Modified | `frontend/app/(app)/reviews` | `page.tsx` |
| Modified | `frontend/lib` | `api.ts`, `mock.ts`, `types.ts`, `use-data.ts` |
| Modified | `frontend` | `package-lock.json`, `package.json` |
| Added | `.` | `.coveragerc`, `ACCURACY_REPORT.md`, `FINAL_VALIDATION.md`, `INTEGRATION_GUIDE.md`, `PERFORMANCE_REPORT.md`, `REQUIREMENTS_REVIEW.md`, `TEST_REPORT.md`, `THIRD_PARTY_NOTICES.md` |
| Added | `backend` | `benchmark_ai.py`, `conftest.py`, `evaluate_ai.py`, `requirements-dev.txt`, `test_accuracy.py`, `test_api.py`, `test_cluster_expansion.py`, `test_clustering.py`, `test_database.py`, `test_fallback.py`, `test_gemini.py`, `test_pipeline.py`, `test_review_analyzer.py`, `test_task_generator.py`, `test_timeout.py` |
| Added | `backend/services` | `evidence.py`, `pending.py`, `pipeline.py` |
| Added | `backend/tests` | `browser_smoke.py`, `test_evaluation.py`, `test_evidence.py`, `test_integration.py`, `test_pending.py`, `test_pipeline_offline.py`, `test_privacy.py`, `test_retry.py` |
| Added | `data/evaluation/run_2026-12-14` | `metrics.json`, `predictions.json`, `reviewpulse-judgments-2026-12-14.json` |
| Added | `data/evaluation` | `synthetic_v1.json` |
| Added | `frontend/components` | `summary-cards.tsx` |
