# ReviewPulse requirements review

**14 December 2026 · Integration branch · D3 design review and D2 release traceability**

## 1. Decision

**D3 has the required sections and diagram counts. Submission is unverified.** Check the date and receipt first. The assignment specifies 02 December 2026. The copy reviewed has a filename suffix, two relative reference links and corrupted characters on the cover. The team can address these issues independently of the release backlog.

**Evaluation update.** The 30 frozen predictions were hand-scored with ChatGPT assistance. NFR-30 is Completed for this synthetic test only. All 30 were judged correct with zero invented claims. The automated root-cause proxy was 29/30. NFR-3 remains Implemented but Target Not Met at 149.770 s for 100 reviews. The 20-review application demo is separate from both measurements.

**Next decisions.** Check D3 receipts, then coordinate project-scoped recovery and user overrides. Keep deterministic task text as requested and document the UC-02 difference. See [tests](TEST_REPORT.md), [accuracy](ACCURACY_REPORT.md), [performance](PERFORMANCE_REPORT.md) and [integration](INTEGRATION_GUIDE.md).

### Basis and boundaries

| Source | Pages or scope | Use in this review |
|---|---|---|
| Assignment 3 – Software Design Document, `4375524a-9775-40fc-be34-b8b8c9671a99.pdf` | 1–2, found in the same course directory | Specific D3 instructions, submission format and date |
| `ReviewPulse_D1_SDP.pdf` | 1–11 | Scope, success criteria, initial roles, risks, review and AI-use commitments |
| `ReviewPulse_D2_SRS.pdf` | 1–18 | Release baseline. Sections 3.1–3.3 and 4 supply acceptance criteria, use cases and numbered requirements. Section 5 illustrates the complete flow. |
| `ReviewPulse_D3_SDD (1).pdf` | 1–16, including visual inspection and link targets | Team design proposal. Page 16 explicitly calls for validation. |
| `week1-slides.pdf`, `week6-slides.pdf` | Slide 42 in each | Schedule and earlier UML guidance. Where these differ, this review follows the assignment-specific brief. |
| [Team plan](TEAM_PLAN.md), [API contract](API_CONTRACT.md), [README](README.md) | Entire files | Current ownership, proposed interfaces, local setup and known documentation drift |
| Local code, test files, synthetic examples, saved results, prior handover and previous build session | Evidence register below | The evaluation and original replay are historical evidence. E2E covers the integration branch. Remote heads and locally available history were checked. The submission portal, deployment and unpublished team code remain unverified. No new 100-review benchmark. |

## 2. D3 submission checklist

The assignment asks for a **Software Design Document** explaining how the system will be built. D2 describes the first release by semester end. Completing all 60 requirements is a separate release objective.

| Item | Instructor's instruction | Evidence in the team's SDD | Decision |
|---|---|---|---|
| Report | One main SDD PDF | 16 pages, including design validation on p. 16 | Present |
| Introduction | Purpose, scope, intended audience, links to D1 and D2 | p. 1, sections 1.1–1.4 | Both link annotations exist. Portability needs checking. |
| System overview | One paragraph derived from D2, key features and stack | p. 2 | Present |
| System diagram | Show services, components and technologies | p. 2, Next.js, FastAPI, scheduler, authorization, import, analysis, tasks, external systems and databases | Present, additional to the UML count |
| Use case diagrams | At least 2 key feature diagrams | pp. 3–4, review analysis and project/board | 2/2 |
| Class diagrams | At least 3 diagrams of key classes | pp. 5–7, accounts/projects, reviews/analysis, tasks/board | 3/3 |
| Sequence diagrams | At least 3 key scenarios | pp. 8–10, import and analysis, generation, movement | 3/3 |
| Activity diagrams | At least 3 workflows | pp. 11–13, validation/import, AI analysis, clustering/generation | 3/3 |
| State machines | At least 2 key entities | pp. 14–15, task and review lifecycles | 2/2 |
| File naming | `ReviewPulse_D3_SDD.pdf` | The local copy ends in ` (1).pdf`. The suffix may come from a duplicate download. | Check actual upload |
| Optional ZIP | If needed, `ReviewPulse_D3_SDD.zip` containing the main PDF and all diagrams as individual PDFs | No ZIP needed for the single-PDF route | Optional |
| Submission | Every team member uploads the same file by 02 December 2026 | The cover date alone cannot establish submission. | Not Verified |
| Presentation | No separate D3 presentation listed | Week 1 assigns final presentation to D5 | No D3 action evidenced |
| Demo | No separate D3 demo listed | D1 and the team plan schedule a later demonstration | No D3 action evidenced |
| Test report or test plan | Neither listed for D3 | Week 1 lists test plan and implementation for D4 | Maintain evidence for later delivery |
| Other artifacts | No separate code archive, implementation, RTM, new D1/D2 copies or standalone deployment report requested in Assignment 3 | D1 and D2 links are required. This review is an internal aid. | Avoid expanding the submission without instructions |

**Count check.** All 13 required UML diagrams appear, plus one system diagram. This establishes coverage by type. Diagram semantics and file delivery still need review.

### D3 risks in order of urgency

Effort is estimated in person-hours for the next action, excluding any wait for instructor feedback. These are planning estimates.

| Order | Owner | Observation and next action | Estimate |
|---|---|---|---|
| 1 | All | Check submission records for all three members and any extension or replacement policy. If the file was already accepted, preserve the submitted version. | 0.25–0.5 h |
| 2 | Ömer + Eylül | The links on p. 1 point to relative filenames `ReviewPulse_D1_SDP.pdf` and `ReviewPulse_D2_SRS.pdf`. The siblings exist locally. Test from a different directory with instructor permissions and use stable accessible links if needed. | 0.25–0.75 h |
| 3 | Burak + Ömer | Fix missing Turkish glyphs in Ömer's surname on p. 1 and check the split role label in ProjectMember on p. 5. Embed an appropriate font and inspect the export. | 0.25–0.5 h |
| 4 | All | Check the arrows and labels on pp. 8–15. On p. 12, clarify that invalid category, score or cause returns to retry. On p. 13, make the empty and sub-three paths explicit. Confirm p. 14 owner deletion and p. 15 scheduled retry and override behavior as design decisions. | 0.5–1 h |
| 5 | Eylül + Ömer | Check the mapping from proposed services, job responses and cluster references to current functions. Confirm UC-02 wording and record AI-assisted decisions per D1. Keep proposed behavior clearly labelled. | 0.5–1 h |
| 6 | All | If a submission is still permitted, confirm exact filename, open the final file independently and compare all three copies or receipts. | 0.25–0.5 h |

**Planning total for these six checks and any indicated document edits** is 2–4.25 person-hours. Access to the editable source is assumed. Recreating diagrams, waiting for permission and release implementation are excluded. The brief does not establish a late-submission option.

## 3. Evidence register

The initial review used selected offline tests. After implementation, full pytest discovery ran with mock providers and isolated SQLite databases. Historical provider timings are retained.

| Code | Source or method | Result and boundary |
|---|---|---|
| API | [test_api.py](backend/test_api.py), [test_starter.py](backend/tests/test_starter.py) | Both passed. Mocked analysis, health, review IDs, saved analyses, task retrieval, status change, re-analysis, duplicate prevention, invalid status 422 and missing task 404. Covers project 1 only. |
| DB | [test_database.py](backend/test_database.py), [test_cluster_expansion.py](backend/test_cluster_expansion.py) | Both passed. Analysis upsert, exact-match task reuse, generated IDs, expansion from three to five reviews, priority update and retained status, assignee and due date. |
| CL | [test_clustering.py](backend/test_clustering.py) | Passed. Same-category grouping, distinct login issue, positive feature request and exclusion of generic praise. |
| TG | [test_task_generator.py](backend/test_task_generator.py) | Passed. Three qualifying groups, two-review exclusion, all three priorities, To Do and exact review IDs. |
| RT | [test_timeout.py](backend/test_timeout.py), [test_fallback.py](backend/test_fallback.py) | Both passed with fake clients. Two failures on model one, then success on model two. These tests check current behavior only. |
| ACC | [test_accuracy.py](backend/test_accuracy.py), [sample_reviews.json](data/sample_reviews.json) | Rerun against 20 saved synthetic development examples. All 20 matched expected category, sentiment, keyword groups and score sign/range. Completeness was 20/20. The script's pass condition checks keywords and completeness. No independent technical cause or hallucination adjudication. |
| LIVE | [Frozen references](data/evaluation/synthetic_v1.json), [local run description and hashes](ACCURACY_REPORT.md) | Gemini 3.5 Flash, 30 synthetic reviews, three batches and two HTTP 504 recoveries. Category 29/30, sentiment 30/30, keyword-only 20/21, exact labels 9/9, combined proxy 29/30, score consistency and completeness each 30/30. HUMAN records the separate manual outcome. |
| HUMAN | [Human scoring and hashes](ACCURACY_REPORT.md), D2 §4.7 p. 16 | 30/30 exact ID and text matches, 30 correct, zero incorrect, zero invented claims. Human review with ChatGPT assistance. No independent second review was performed or required by the SRS. |
| PLAY | Historical starter replay through clustering and generation | 20 reviews, 20 analyses. Groups 1–5, 6–9, 10–13, 14–16, 19, 20. Four cards, priorities Critical, Critical, Moderate, Low. All 16 linked IDs resolved to samples. Stored and regenerated ID sets matched. |
| OPEN | [test_pending.py](backend/tests/test_pending.py), FastAPI TestClient | Eight OpenAPI paths and HTTP 200 for /docs. Mixed failures return 503 and preserve earlier cards. Pending retry verifies 409, idle, success and cleanup. No auth scheme. |
| FAIL | [test_retry.py](backend/tests/test_retry.py) and [test_pending.py](backend/tests/test_pending.py) | One initial call and at most three retries, 2/4/8 s waits. Two exhausted batches made eight mock calls. Failed IDs persisted and successful batches survived repeated recovery. |
| MASK | [test_privacy.py](backend/tests/test_privacy.py) | Ten offline cases cover contact patterns, handles, import-only aliases and redaction of output. Free-form PII remains a risk. |
| VAGUE | [test_evidence.py](backend/tests/test_evidence.py) | Exact fallback, praise separation, 200/201 characters, placeholder exclusion from clusters and direct task inputs passed with mock data. |
| UI | [Chrome regression](backend/tests/browser_smoke.py) and [test report](TEST_REPORT.md) | The production build, three views, status moves, retry, deduplication and 503 path passed with a temporary database. No drag or latency measurement. |
| E2E | [Live feature validation](TEST_REPORT.md) | A single real 20-review submission, two first-attempt responses, seven groups, four cards, 15 links and zero pending. Saved review fields and analytics matched the API. This sample differs from the 30-case evaluation. |
| VIEW | Earlier starter Chrome check | Three sections and four cards at 1280, 768 and 390 px without horizontal overflow. Tab reached Analyze Reviews and a move button. E2E adds the other pages. Full keyboard operation and contrast remain unverified. |
| STYLE | pycodestyle and earlier ESLint check | Seven legacy W292 final-newline findings remain in test files. ESLint 9.39.5 previously stopped because it found no flat configuration. |
| PERF | Earlier handover, section 19, checked against [benchmark_ai.py](backend/benchmark_ai.py) | **Failed.** 100/100 results, AI 149.754 s, clustering 0.014958 s, generation 0.000299 s, total 149.770 s, 0.67 reviews/s, 8 groups and 7 tasks. Ten batches, two workers, 429/503/504 reported. Twenty examples repeated with fresh IDs. No DB write or end-to-end UI timing. |
| SRC | Static inspection of the files named in the row | A missing route or screen describes this local snapshot. Other teammates' work remains unverified. |

The [test report](TEST_REPORT.md) describes 72 offline cases, coverage scope and repeatable commands. Direct invocation of legacy live scripts, the benchmark, live evaluation and nonempty analysis endpoints can spend quota. The separate live evaluation used five requests including two retries. See [accuracy results](ACCURACY_REPORT.md).

## 4. Requirements traceability matrix

**Priority rule.** D2 §1.2 makes “shall” mandatory. Every numbered FR and NFR uses it, so each has **Must-have** as its formal priority. D2 assigns different MoSCoW levels to related stories. The second line in a priority cell shows that separate story priority, with M for Must-have, S for Should-have and C for Could-have. Story links are interpretive. They do not reduce an NFR or silently remove a numbered obligation. Section 5 lists the full story priorities, including the single explicit exclusion.

**Status rule.** Completed means the numbered behavior is supported locally by direct evidence. Partially Completed means a working part is observed and the row identifies the remaining acceptance gap. Not Verified covers absent teammate work, missing test evidence and unknown environments. Not Implemented is reserved for confirmed omissions, such as the specific UC-02 provider step discussed below. Implemented but Target Not Met means a measured failure. These labels apply to the available evidence, without grading individual teammates.

| Scope | Completed | Partially Completed | Not Implemented | Not Verified | Implemented but Target Not Met | Total |
|---|---:|---:|---:|---:|---:|---:|
| Functional | 6 | 8 | 0 | 14 | 0 | 28 |
| Non-functional | 4 | 12 | 0 | 15 | 1 | 32 |
| Total | 10 | 20 | 0 | 29 | 1 | 60 |

The 29 unverified rows include tests and team-owned functionality outside this snapshot. Counts cannot determine a project completion percentage. The story and use-case checks below are additional acceptance evidence and are excluded from this count.

**Reading the rows.** The first person listed coordinates the next action, based on the team plan or a proposed assignment where no explicit owner exists. Source links point to existing files inspected, including the nearest integration point for unverified features. Hours are rough person-hours for verification or a first implementation pass if missing. A zero indicates no required correction identified for the numbered behavior. Shared work appears more than once. Do not sum rows. Performance estimates cover investigation and testing only.

### Accounts and projects · D2 p. 12

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| FR-1 | Register by email and password. | Must-have<br>US-01 M | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[schemas.py](backend/schemas.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | OPEN, SRC. No local registration. | Account and duplicate-email flow unverified. | Verify sign-up, automatic login and duplicate error. | 2–4 |
| FR-2 | Authenticate and maintain a token session. | Must-have<br>US-01 M | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[api.ts](frontend/lib/api.ts)<br>[Board](frontend/app/%28app%29/board/page.tsx) | OPEN, SRC. No session flow. | JWT session and login lockout unverified. | Verify sign-in, persistence, expiry and lockout. | 3–5 |
| FR-3 | Create, rename and delete projects, each with one App Store app ID. | Must-have<br>US-02 M | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[database.py](backend/database.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | OPEN. Only project 1. | Project lifecycle and app ID validation unverified. | Exercise valid and unknown IDs, rename, deletion and listing. | 4–7 |
| FR-4 | An owner adds members as Owner or Developer. | Must-have<br>US-03 S | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[database.py](backend/database.py)<br>[schemas.py](backend/schemas.py) | OPEN. No membership route. | Invites and role restrictions unverified. | Test both roles by email and denial of member removal by a Developer. | 3–5 |

### Review import · D2 pp. 12–13

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| FR-5 | Import reviews by app ID from the public App Store feed. | Must-have<br>US-04 M | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[api.ts](frontend/lib/api.ts)<br>[sample_reviews.json](data/sample_reviews.json) | SRC. Local JSON read only. | Feed retrieval, error handling and import UI unverified. | Verify one-click import, repeat import and unchanged data on outage. | 4–8 |
| FR-6 | Import CSV or JSON with at least rating, text and date. | Must-have<br>US-05 M | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[schemas.py](backend/schemas.py)<br>[sample_reviews.json](data/sample_reviews.json)<br>[sample_reviews.csv](data/sample_reviews.csv) | API reads a fixture. OPEN has no upload. | Parser, rejection and skipped counts unverified. | Try both formats, missing text, invalid type and files over 10 MB. | 4–7 |
| FR-7 | Use APScheduler to import new reviews every hour. | Must-have<br>US-07 M | Ömer, Eylül | Not Verified | [main.py](backend/main.py)<br>[requirements.txt](backend/requirements.txt)<br>[pipeline.py](backend/services/pipeline.py) | SRC. No scheduler entry in local requirements. | Hourly job, project toggle and failure log unverified. | Simulate an hour, analyse new rows and check failure reason and time. | 3–6 |
| FR-8 | Store rating, title, text, date, app version, country and source per review. | Must-have<br>US-04 M, US-05 M | Ömer | Partially Completed | [schemas.py](backend/schemas.py)<br>[sample_reviews.json](data/sample_reviews.json)<br>[database.py](backend/database.py) | API, PLAY. All fields available in samples. | Local DB stores analyses and tasks only. Imported review storage unverified. | Check persistence after restart and project ownership of every field. | 2–4 |
| FR-9 | Prevent duplicate review storage. | Must-have<br>US-04 M | Ömer | Not Verified | [database.py](backend/database.py)<br>[main.py](backend/main.py) | DB covers tasks and analysis upserts only. | Deduplication of imported reviews unverified. | Verify repeated, overlapping and concurrent imports per project. | 2–4 |
| FR-10 | Filter reviews by rating, category, sentiment, date range and app version. | Must-have<br>US-06 S | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[Reviews](frontend/app/%28app%29/reviews/page.tsx)<br>[api.ts](frontend/lib/api.ts) | OPEN, API. Unfiltered list. | Combined filters, newest-first ordering and pagination unverified. | Verify combinations and page boundaries at 50 and 51 results. | 3–6 |

### AI analysis · D2 p. 13

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| FR-11 | Send every new review to Gemini and store one of Crash/Bug, UX/UI, Billing/Subscription, Feature Request or Other. | Must-have<br>US-08 M | Eylül, Ömer | Partially Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[main.py](backend/main.py)<br>[schemas.py](backend/schemas.py)<br>[database.py](backend/database.py) | API, ACC, PLAY, LIVE. All labels present. Case 1027 differed from the category reference. | Manual demo sends the whole sample. Automatic new-only selection unverified. | Use imported IDs, test pure praise and verify successful items are skipped on retry. | 2–4 |
| FR-12 | Persist a sentiment label and a score from −1.0 to +1.0 per review. | Must-have<br>US-09 M | Eylül, Ömer | Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[schemas.py](backend/schemas.py)<br>[database.py](backend/database.py) | ACC, DB, LIVE. Sign/range and persistence checked. All 30 new scores were consistent. | No observed storage gap. LIVE includes five neutral cases. | Keep a neutral and boundary regression when extending tests. | 0 |
| FR-13 | Store a complaint root-cause summary of at most 200 characters. | Must-have<br>US-10 M | Eylül | Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[schemas.py](backend/schemas.py)<br>[database.py](backend/database.py)<br>[clustering.py](backend/services/clustering.py)<br>[evidence.py](backend/services/evidence.py) | VAGUE, DB. Prompt, validation, persistence and exclusion tests pass. | LIVE matched all five vague labels. HUMAN accepted all 30 summaries in this synthetic run. | Keep the regression and separate synthetic from field evidence. | 0 |
| FR-14 | Mark failed reviews “Pending analysis” and retry them later. | Must-have<br>US-08 M | Ömer, Eylül | Partially Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[pipeline.py](backend/services/pipeline.py)<br>[main.py](backend/main.py)<br>[database.py](backend/database.py)<br>[pending.py](backend/services/pending.py) | FAIL, OPEN. Manual retry processes pending IDs only and retains completed batches. | Scheduled retry and project-aware storage await integration. | Map the recovery service to the team scheduler and verify after restart. | 2–4 |
| FR-15 | Let users correct the category and retain it on re-analysis. | Must-have<br>US-11 S | Ömer, Burak, Eylül | Not Verified | [database.py](backend/database.py)<br>[schemas.py](backend/schemas.py)<br>[Reviews](frontend/app/%28app%29/reviews/page.tsx)<br>[review_analyzer.py](backend/services/review_analyzer.py) | SRC. Local upsert replaces the payload. | Correction UI, user-edited flag and preservation in integrated code unverified. | Verify edit marker, retry, re-analysis and downstream counts with a corrected category. | 3–6 |

### Task generation · D2 p. 13

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| FR-16 | Group analysed reviews by category and similarity of root cause. | Must-have<br>US-13 M | Eylül | Completed | [clustering.py](backend/services/clustering.py)<br>[pipeline.py](backend/services/pipeline.py) | CL, PLAY, E2E. Six groups in the original replay and seven on the new run. ID 10 scored 0.384900 against 11–13, below 0.40. | Core grouping verified. Broader semantic quality and cluster detail UI are separate checks. | Retain fixtures and audit paraphrases, order sensitivity and placeholder handling under FR-13. | 0 |
| FR-17 | Create a task card for each cluster of at least three reviews. | Must-have<br>US-14 M | Eylül, Ömer | Completed | [task_generator.py](backend/services/task_generator.py)<br>[database.py](backend/database.py)<br>[pipeline.py](backend/services/pipeline.py) | TG, DB, API, PLAY. Three qualifies, two excluded, exact and expanded sets reused. | Numbered trigger met locally. UC-02 text generation differs. Split and merge policy remains open. | Keep threshold tests and retain the documented UC-02 template decision. | 0 |
| FR-18 | Assign Critical, Moderate or Low using cluster size, mean rating and mean sentiment. | Must-have<br>US-14 M | Eylül | Completed | [task_generator.py](backend/services/task_generator.py)<br>[schemas.py](backend/schemas.py) | TG, PLAY. All levels observed. | No prescribed weighting in D2. Threshold calibration remains a design decision. | Retain factor and boundary tests when tuning. | 0 |
| FR-19 | Link each generated task to its cluster reviews and show verbatim excerpts on the card. | Must-have<br>US-15 M | Burak, Ömer, Eylül | Partially Completed | [task_generator.py](backend/services/task_generator.py)<br>[database.py](backend/database.py)<br>[Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts) | TG, PLAY, UI. Sample IDs resolve. UI shows count. | No local excerpt list, rating, date, version or device context. Integrated view unverified. | Resolve IDs within project and show original text and metadata with authorization. | 3–6 |

### Kanban board · D2 p. 13

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| FR-20 | Display tasks in To Do, In Progress and Resolved columns. | Must-have<br>US-16 M | Burak | Completed | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[schemas.py](backend/schemas.py) | UI, E2E. Three sections, four cards, counts restored to 4/0/0. | No local column gap. | Keep populated and empty board checks. | 0 |
| FR-21 | Move cards by drag and drop and persist status. | Must-have<br>US-16 M | Burak, Ömer | Partially Completed | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py)<br>[database.py](backend/database.py) | API, UI. Button moves survive refresh. | Drag interaction and cross-member refresh unverified. | Verify mouse and keyboard moves, reload, another member and failed saves. | 3–6 |
| FR-22 | Allow creation, editing, deletion and assignment of tasks. | Must-have<br>US-17 M, US-18 S | Ömer, Burak | Partially Completed | [schemas.py](backend/schemas.py)<br>[database.py](backend/database.py)<br>[main.py](backend/main.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | DB preserves assigned IDs. OPEN exposes only status edits. | Manual CRUD and assignment flows unverified. | Test create in To Do, edit, confirm deletion without deleting reviews, assign and show member. | 5–9 |
| FR-23 | Set a task due date and highlight overdue tasks. | Must-have<br>US-18 S | Burak, Ömer | Partially Completed | [schemas.py](backend/schemas.py)<br>[database.py](backend/database.py)<br>[Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts) | DB retains due date on expansion. | Date input, display and overdue state unverified. | Check date changes, overdue boundary and My tasks. | 2–4 |
| FR-24 | Filter board by category, severity and assignee. | Must-have<br>US-19 C | Burak, Ömer | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py) | SRC. Only grouping by status. | Filters and free-text search unverified. | Test combined filters across columns and title/description search. | 2–4 |

### Dashboard and administration · D2 p. 14

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| FR-25 | For a selected date range show processed total, category counts, negative ratio and top three recurring clusters. | Must-have<br>US-20 M | Burak, Ömer | Partially Completed | [Analytics](frontend/app/%28app%29/analytics/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py)<br>[pipeline.py](backend/services/pipeline.py) | E2E. 20 processed, 75% negative, 2.5 mean rating. Five category counts verified. | Date range and top three recurring clusters unverified. | Verify all values and charts against a dated fixture including an empty range. | 4–8 |
| FR-26 | Show weekly mean sentiment and average rating by app version. | Must-have<br>US-21 S | Burak, Ömer | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[main.py](backend/main.py)<br>[schemas.py](backend/schemas.py) | SRC. Scores and version fields only. | Time and version aggregates unverified. | Compare weekly and version groups with hand-calculated results. | 3–5 |
| FR-27 | Allow administrators to manage the Gemini key and deactivate users. | Must-have<br>US-22 S | Ömer, Burak | Not Verified | [review_analyzer.py](backend/services/review_analyzer.py)<br>[main.py](backend/main.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | OPEN, SRC. Environment loading only. | Admin rotation, encrypted storage and deactivation unverified. | Test authorized changes with dummy values, masking and blocked login. | 4–8 |
| FR-28 | Export the task list as CSV. | Must-have<br>US-23 C | Burak, Ömer | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py) | OPEN, SRC. No export in local board. | CSV and filter-aware selection unverified. | Check required columns, quoting, linked counts and active filters. | 1–3 |

### Performance · D2 p. 14

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-1 | Load board, review list and dashboard in under 2 s with 5,000 reviews. | Must-have | Burak, Ömer | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py)<br>[database.py](backend/database.py) | VIEW covers four cards only. | No 5,000-review timing. | Seed a test project and time each page separately. | 2–4 |
| NFR-2 | Save a moved card in under 500 ms. | Must-have<br>US-16 M | Ömer, Burak | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py)<br>[database.py](backend/database.py) | API, UI verify persistence only. | No time-to-save measurement. | Measure move initiation through confirmed persistence across repeated moves. | 1–2 |
| NFR-3 | Classify 100 reviews within 15 s. | Must-have<br>US-08 M | Eylül, Ömer | Implemented but Target Not Met | [benchmark_ai.py](backend/benchmark_ai.py)<br>[review_analyzer.py](backend/services/review_analyzer.py)<br>[pipeline.py](backend/services/pipeline.py) | PERF. AI alone 149.754 s, total 149.770 s. | Target missed even before clustering. Background execution does not shorten inference. | Analyse prior per-batch latency and quota constraints. Plan a separately authorized retest or agree a documented scope change. | 3–6 |
| NFR-4 | Support at least 20 concurrent users without errors. | Must-have | Ömer, Burak | Not Verified | [main.py](backend/main.py)<br>[database.py](backend/database.py)<br>[api.ts](frontend/lib/api.ts) | SRC. Two worker threads address a different workload. | No concurrent-user test. | Exercise 20 independent sessions with mixed reads and writes. Record errors. | 2–4 |
| NFR-5 | Run LLM analysis in the background and keep the UI responsive. | Must-have<br>US-07 M, US-08 M | Ömer, Eylül, Burak | Partially Completed | [main.py](backend/main.py)<br>[pipeline.py](backend/services/pipeline.py)<br>[review_analyzer.py](backend/services/review_analyzer.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | UI, API. Async fetch and worker threads inside a blocking request. | No independent job lifecycle locally. Move buttons disabled during analysis. | Verify early job acknowledgement, progress, usable board and recovery after refresh. | 4–8 |

### Security · D2 p. 14

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-6 | Hash passwords with bcrypt and never store or log plaintext passwords. | Must-have<br>US-01 M | Ömer | Not Verified | [main.py](backend/main.py)<br>[schemas.py](backend/schemas.py)<br>[requirements.txt](backend/requirements.txt) | OPEN, SRC. No local authentication path. | Storage and logging behavior unverified. | Inspect registration and logging with synthetic credentials and verify bcrypt hashes. | 1–3 |
| NFR-7 | Require valid JWTs for all API endpoints except sign-up and login. Expire after 24 h. | Must-have<br>US-01 M | Ömer | Not Verified | [main.py](backend/main.py)<br>[api.ts](frontend/lib/api.ts) | OPEN. Demo accepts anonymous access. | Team authentication coverage and expiry unverified. | Check every endpoint including health against the stated exceptions and test expired tokens. | 2–4 |
| NFR-8 | Enforce membership-based project access and Owner, Developer and Administrator roles. | Must-have<br>US-03 S | Ömer | Not Verified | [main.py](backend/main.py)<br>[database.py](backend/database.py)<br>[schemas.py](backend/schemas.py) | OPEN, SRC. Fixed project 1 only. | Cross-project isolation and role enforcement unverified. | Use two projects and three roles. Verify denied reads, edits and evidence access. | 3–6 |
| NFR-9 | Keep the Gemini key in the environment or encrypted DB, never in browser or Git. | Must-have | Eylül, Ömer | Partially Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[api.ts](frontend/lib/api.ts)<br>[.gitignore](.gitignore) | SRC. Server loads from environment. Frontend source uses API URL. Ignore rules present. | No configured key found in reachable Git blobs, upload candidates or frontend build. Deployment secrets and other team configurations remain unverified. | Check deployment and team configuration without exchanging credentials. | 0.5–1 |
| NFR-10 | Use HTTPS for all deployed traffic. | Must-have | Ömer, Burak | Not Verified | [api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py) | SRC. Loopback HTTP is local only. | No deployed transport evidence. | Check frontend, API and redirects in the deployment. | 1–2 |
| NFR-11 | Passwords must have at least eight characters, one letter and one digit. | Must-have<br>US-01 M | Ömer, Burak | Not Verified | [schemas.py](backend/schemas.py)<br>[main.py](backend/main.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | OPEN, SRC. No local password flow. | Policy and messages unverified. | Test seven/eight characters and missing letter or digit on server and form. | 0.5–1.5 |
| NFR-12 | Exclude reviewer nicknames from Gemini and delete project reviews with the project. | Must-have<br>US-03 S | Eylül, Ömer | Partially Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[schemas.py](backend/schemas.py)<br>[database.py](backend/database.py)<br>[main.py](backend/main.py)<br>[test_privacy.py](backend/tests/test_privacy.py) | MASK. Output and input tested with nicknames, handles and common contact formats. | Unknown identifiers can escape masking. Project deletion unverified. | Map author fields on import and test project-scoped deletion including pending rows. | 2–4 |

### Usability · D2 p. 15

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-13 | A new PM creates a project, imports and sees generated tasks in 10 min without a manual. | Must-have<br>US-02 M, US-04 M, US-14 M | Burak, Ömer, Eylül | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[main.py](backend/main.py)<br>[api.ts](frontend/lib/api.ts) | UI starts with sample data. | No end-to-end timed user trial. | Observe first-time PMs on a clean project without coaching. | 1–3 |
| NFR-14 | Provide English text and consistent colors, controls and layout across pages. | Must-have | Burak | Partially Completed | [Board](frontend/app/%28app%29/board/page.tsx)<br>[globals.css](frontend/app/globals.css)<br>[layout.tsx](frontend/app/%28app%29/layout.tsx) | VIEW, SRC. English Board, Reviews and Analytics share the app shell. | Login, import and project views unverified. | Review all integrated screens, including empty and error states. | 1–2 |
| NFR-15 | Meet WCAG 2.1 AA color contrast for text and controls and support keyboard use on the board. | Must-have<br>US-16 M | Burak | Partially Completed | [globals.css](frontend/app/globals.css)<br>[Board](frontend/app/%28app%29/board/page.tsx) | VIEW. First two buttons focusable. | No complete keyboard flow or contrast report. | Check contrast for badges, text, controls and focus. Complete a keyboard-only card move. | 2–4 |
| NFR-16 | Every error explains what failed and what to do next. | Must-have | Burak, Ömer | Partially Completed | [api.ts](frontend/lib/api.ts)<br>[main.py](backend/main.py)<br>[Board](frontend/app/%28app%29/board/page.tsx) | UI, OPEN, API. Analysis 503 and pending retry verified. The client displays status and string details. | Recovery guidance for other errors remains unverified. | Verify contextual action messages for validation, permissions, service and network errors. | 2–4 |
| NFR-17 | Include a short README user guide and tooltips for main actions on each page. | Must-have | Burak, Eylül | Partially Completed | [README.md](README.md)<br>[Board](frontend/app/%28app%29/board/page.tsx) | SRC. Setup and short board recovery guide present. | Guide updated. Main-action tooltips remain unverified. | Verify accessible tooltips for primary controls. | 1–3 |

### Reliability and availability · D2 p. 15

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-18 | Maintain 99% availability during the demo and evaluation period. | Must-have | Ömer, team | Not Verified | [main.py](backend/main.py) | API checks health at a single instant. | No monitoring window or uptime record. | Agree window and monitor availability. Report downtime and denominator. | 1–2 |
| NFR-19 | Keep board, dashboard and review list usable during Gemini or App Store failure. | Must-have<br>US-04 M, US-08 M | Ömer, Burak, Eylül | Partially Completed | [main.py](backend/main.py)<br>[Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts) | OPEN, UI. Saved routes reachable after simulated analysis outage. | The three views loaded after a mocked partial Gemini failure. App Store outage behavior remains unverified. | Simulate both outages with seeded data and verify all three views independently. | 2–4 |
| NFR-20 | Retry failed LLM calls up to three times with increasing delays, then mark Pending analysis. | Must-have<br>US-08 M | Eylül, Ömer | Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[main.py](backend/main.py)<br>[database.py](backend/database.py)<br>[pending.py](backend/services/pending.py) | RT, FAIL, OPEN. Shared batch ceiling, backoff, fallback, persisted pending state. | Automatic later rescheduling is tracked under FR-14. | Retain exhaustion and recovery tests during integration. | 0 |
| NFR-21 | Back up the DB automatically daily and restore in under 30 min. | Must-have | Ömer | Not Verified | [database.py](backend/database.py)<br>[.gitignore](.gitignore) | SRC. One local backup filename exists. | No schedule or timed restore evidence. | Review scheduled logs and time a restore into an isolated database. | 2–4 |

### Maintainability · D2 p. 15

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-22 | Check Python against PEP 8 and JavaScript against ESLint. | Must-have | All | Partially Completed | [schemas.py](backend/schemas.py)<br>[main.py](backend/main.py)<br>[Board](frontend/app/%28app%29/board/page.tsx)<br>[package.json](frontend/package.json) | STYLE. Seven legacy Python newline findings. ESLint did not run its rules. | Python findings open. Frontend configuration unverified outside this tree. | Review findings, agree ESLint config and rerun both checks. | 1–3 |
| NFR-23 | Every merge into dev or main follows a PR reviewed by another member. | Must-have | All | Not Verified | [README.md](README.md)<br>[TEAM_PLAN.md](TEAM_PLAN.md) | SRC. D1 defines a policy only. | Merged PRs 1–4 are visible in local history. Independent approval for every merge is unverified. | Obtain review evidence from the team when permitted. | 0.5–1 |
| NFR-24 | Separate import, analysis, tasks, board and auth modules. Confine provider replacement to analysis. | Must-have | Ömer, Eylül | Partially Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[clustering.py](backend/services/clustering.py)<br>[task_generator.py](backend/services/task_generator.py)<br>[main.py](backend/main.py)<br>[pipeline.py](backend/services/pipeline.py) | SRC. Provider calls isolated in analyzer. Task and clustering modules separate. | Task persistence sits in the SQLite adapter. Import and auth boundaries unverified. | Confirm integrated module boundaries and replace analyzer with a test double in a pipeline test. | 2–5 |
| NFR-25 | Automated unit tests cover at least 60% of core backend lines. | Must-have | Eylül, Ömer | Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[clustering.py](backend/services/clustering.py)<br>[task_generator.py](backend/services/task_generator.py)<br>[database.py](backend/database.py)<br>[pipeline.py](backend/services/pipeline.py)<br>[.coveragerc](.coveragerc) | 72 passing tests and 448/448 covered core statements (100.00%). | Branch coverage and the integrated team project have separate scopes. | Rerun coverage after team integration. | 0 |
| NFR-26 | Generate REST API documentation automatically with FastAPI OpenAPI at /docs. | Must-have | Ömer | Completed | [main.py](backend/main.py)<br>[schemas.py](backend/schemas.py) | OPEN. /docs returned 200 and OpenAPI listed all eight routes. | No local documentation-generation gap. | Repeat route inventory after integration. | 0 |

### Compatibility · D2 p. 16

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-27 | Support latest two versions each of Chrome, Firefox, Edge and Safari. | Must-have | Burak | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[package.json](frontend/package.json) | VIEW tested only one Chrome version. | Eight-version matrix unverified. | Run the main flows in both versions of all four browsers. | 3–6 |
| NFR-28 | Support responsive use down to 768 px and phone viewing. | Must-have | Burak | Partially Completed | [Board](frontend/app/%28app%29/board/page.tsx)<br>[globals.css](frontend/app/globals.css) | VIEW. No overflow on sampled widths. | Only board checked. Phone editing controls still visible. Viewing expectations need confirmation. | Verify integrated layouts at 768 px and phone width. Clarify viewing-only policy. | 1–3 |
| NFR-29 | Run backend on Windows, macOS and Linux with Python 3.10 or later. | Must-have | Ömer, Eylül | Not Verified | [requirements.txt](backend/requirements.txt)<br>[main.py](backend/main.py) | API, RT and other offline tests on macOS Python 3.14.3 only. | Minimum Python and two other platforms unverified. | Run clean installs, startup and offline tests across the OS matrix including Python 3.10. | 2–4 |

### AI accuracy and success criteria · D2 p. 16

| Requirement ID | Requirement description | Priority | Responsible team member | Implementation status | Relevant source files | Test evidence | Missing functionality or evidence | Recommended next action | Hours |
|---|---|---|---|---|---|---|---|---|---:|
| NFR-30 | Reach at least 85% correct root causes on hand-labelled reviews without hallucinated defects. | Must-have<br>US-10 M | Eylül | Completed | [review_analyzer.py](backend/services/review_analyzer.py)<br>[evaluate_ai.py](backend/evaluate_ai.py)<br>[synthetic_v1.json](data/evaluation/synthetic_v1.json)<br>[accuracy report](ACCURACY_REPORT.md) | HUMAN. 30/30 correct (100%), zero incorrect and zero invented claims. Automated checks separately yielded 20/21 keyword hits and 9/9 labels. | Limited to 30 manually judged synthetic predictions with ChatGPT assistance. No independent or real-world validation claimed. | Retain the unchanged export. Revalidate separately for new prompts, models or real-world claims. | 0 |
| NFR-31 | Trace every generated task back to actual source review text. | Must-have<br>US-15 M | Eylül, Ömer, Burak | Partially Completed | [task_generator.py](backend/services/task_generator.py)<br>[database.py](backend/database.py)<br>[sample_reviews.json](data/sample_reviews.json)<br>[Board](frontend/app/%28app%29/board/page.tsx) | TG, E2E. All 15 links from the four current cards resolve. The earlier PLAY replay had 16. | No proof across imported projects, updates or user-visible evidence. | Verify durable references and authorized text retrieval after reload and expansion. | 2–4 |
| NFR-32 | Review, assign and schedule an AI task in three clicks or fewer. | Must-have<br>US-18 S | Burak, Ömer | Not Verified | [Board](frontend/app/%28app%29/board/page.tsx)<br>[api.ts](frontend/lib/api.ts)<br>[schemas.py](backend/schemas.py) | UI, DB. Assignment metadata survives updates. | No complete interaction or click count verified. | Agree the starting state and count interactions through saved assignee and date. | 1–2 |

## 5. Story acceptance and use cases

D2 pp. 4–11 contain **14 Must-have, 6 Should-have, 3 Could-have and 1 Won't-have** stories. Each row below carries additional criteria into the referenced matrix rows. Ownership, sources, evidence and hours carry over from those rows unless a separate estimate is shown.

| Story | Story priority | Matrix links | Local acceptance check or next test |
|---|---|---|---|
| US-01 | Must-have | FR-1–2, NFR-6–7, NFR-11 | Not Verified. Valid registration logs in immediately. Duplicate email shows “This email is already in use”. Five wrong passwords must block further login for 15 minutes. |
| US-02 | Must-have | FR-3 | Not Verified. Ensure a valid name and App Store ID appear in the list and unknown IDs leave it unchanged. |
| US-03 | Should-have | FR-4, NFR-8 | Not Verified. Invite by registered email. Verify Developer cannot delete the project or remove members. |
| US-04 | Must-have | FR-5, FR-8–9, NFR-19 | Not Verified. One-click import of latest available reviews, complete metadata, repeat safety and no mutation on feed failure. |
| US-05 | Must-have | FR-6, FR-8 | Not Verified. Import every valid row, skip and count missing text, reject wrong types and files over 10 MB with clear feedback. |
| US-06 | Should-have | FR-10 | Not Verified. Combine Crash/Bug and 1–2 stars, newest first, 50 per page. |
| US-07 | Must-have | FR-7, FR-11 | Not Verified. For enabled projects verify hourly import plus analysis and the last failure's time and reason. |
| US-08 | Must-have | FR-11, FR-14, NFR-20 | Partially Completed. Exactly one category, praise as Other supported in saved examples. Manual pending recovery passed. Scheduled recovery remains open. |
| US-09 | Must-have | FR-12 | Completed for demonstrated scope. Saved one-star complaints are negative. Add an explicitly angry fixture and a neutral case for stronger regression coverage. |
| US-10 | Must-have | FR-13, NFR-30 | Completed in the local prompt and validation path. LIVE matched all five insufficient-evidence labels. HUMAN confirms the NFR-30 threshold on this test set. |
| US-11 | Should-have | FR-15 | Not Verified. Confirm “edited by user” marker and persistence on re-analysis. |
| US-12 | Could-have | FR-11, FR-13, FR-10 | Not Verified. English cause requested by prompt. Turkish classification, stored language and filtering require a separate check by Eylül, Ömer and Burak, 3–6 h. |
| US-13 | Must-have | FR-16, FR-19 | Partially Completed. CL and PLAY confirm grouping. Verify title, size and review list when opening a cluster. Ömer and Burak, 2–4 h if absent. |
| US-14 | Must-have | FR-17–18 | Completed for the tested trigger, fields, three priorities and strict expansion. Verify ambiguous matches separately before operating on evolving real clusters. |
| US-15 | Must-have | FR-19, NFR-31 | Partially Completed. Show root summary, original reviews, rating, date, version and any device or iOS references in the text. |
| US-16 | Must-have | FR-20–21 | Partially Completed. Reload after a button move works. Verify drag and visibility after another member's update. |
| US-17 | Must-have | FR-22 | Not Verified. Create by title, edit fields and confirm deletion while keeping source reviews. |
| US-18 | Should-have | FR-22–23, NFR-32 | Partially Completed. DB preservation only. Verify displayed member name, overdue effect and My tasks. |
| US-19 | Could-have | FR-24 | Not Verified. Test all columns with Critical and Crash/Bug selected plus title/description search. |
| US-20 | Must-have | FR-25 | Partially Completed. Counts, distribution, sentiment and average rating passed. Date changes and top three clusters remain open. |
| US-21 | Should-have | FR-26 | Not Verified. Test weekly averages and grouping by version. |
| US-22 | Should-have | FR-27, NFR-9 | Not Verified. New key encrypted, never redisplayed in full, deactivated user cannot log in. |
| US-23 | Could-have | FR-28 | Not Verified. Check filtered CSV with title, category, priority, status and review count. Clarify whether separate statistics are required by the broader story text. |
| US-24 | Won't-have | D2 §1.4 | Not Implemented by explicit release exclusion. No App Store replies. Zero work allocated. |

| Scenario | Observed implementation and evidence | Missing path and next action |
|---|---|---|
| UC-01 · Import and analyse, pp. 11–12 | Partially Completed. API, RT and PLAY show the analysis path for sample reviews. | Verify logged-in owner, valid app, fetch, deduplication, new-only batches and “N reviews imported and analysed”. Feed failure must preserve data. Rate-limited items enter pending. Ömer, Eylül and Burak, 2–4 h integrated test after FR-5–14. |
| UC-02 · Generate tasks, pp. 11–12 | Partially Completed. TG and DB verify automatic creation and expansion. The specific Gemini title/description request is **Not Implemented** in the local generator. | Keep templates as selected and record the design difference. If the literal flow remains binding, Eylül estimates 3–6 h for grounded generation, validation and mocked tests. Burak should verify “No new tasks” for zero qualifying groups, 0.5–1 h. |
| UC-03 · Work on a task, p. 12 | Partially Completed. UI confirms status persistence. D2 pp. 17–18 illustrate the full login-to-resolution journey. | Verify member access, source review detail, drag through In Progress to Resolved, shared status, developer note and PM edit/delete alternative. Ömer and Burak, 2–4 h integrated test, plus 1–3 h for notes if absent. |

## 6. Conflicts and decisions to record

| Sources | Difference | Recommended resolution and effort |
|---|---|---|
| Assignment 3, Week 1 slide 42, Week 6 slide 42 | Week 1 says week 8, Week 6 says week 9 and suggests different diagram counts plus a component/deployment diagram. The specific brief gives a calendar date, five UML types and a system overview diagram. | Follow the dated assignment and verify any subsequent announcement. The p. 2 diagram covers architecture. A separate deployment diagram is not specified in the assignment. Included in D3 check 1. |
| D1 pp. 3, 7, D2 §§1.4, 3.3, D3 p. 14 | D1 mentions four core categories and “Done”, then uses “Resolved”. D2 adds Other and requires Resolved. | Keep five categories and Resolved. Current schema agrees. No change needed. |
| D1 p. 3 vs D2 NFR-32 | “Under 3 clicks” is stricter than “3 clicks or fewer”. | Use the D2 bound for the release and separately report whether the stricter D1 goal was met. Included in NFR-32. |
| D1 pp. 3–6 vs D2 FR-5–7 and NFR-3 | D1 allows simulated ingestion and describes broader batch timing. D2 explicitly requires both feed and file import plus hourly operation, and times classification. | Test both inputs. Report AI and full-pipeline timings separately. Both measured times exceed 15 seconds. Included in FR-5–7 and NFR-3. |
| D2 §1.2, §3.1 and §§3.3–4 | Story priorities conflict with mandatory language for membership, filters, corrections, assignment, dates, analytics trends, admin and CSV export. US-20 adds average rating. US-01 omits password composition. | Plan by story priority while retaining all numbered obligations. Seek a documented decision before reducing scope. Apply the extra criteria together where compatible. Team, 0.5–1 h. |
| D2 §2.1 and UC-02, D3 p. 9, task generator lines 94–130 | The sequence requests grounded text from Gemini. Code selects the first cause and constructs English templates. FR-17 itself specifies a trigger, without requiring a second call. | Decision recorded. Retain templates and document a future batched fallback option in the integration guide. |
| D2 NFR-20, D3 pp. 12 and 15 | The earlier retry loop reset per model. A shared budget and persistent pending IDs now replace that behavior. | Verify automatic recovery with the scheduler under FR-14. |
| D2 US-10, D3 p. 16 | Praise and vague complaints now use distinct evidence labels. | Preserve the evaluated evidence labels in future regressions. |
| D3 pp. 5–10, 15–16 and current schemas | Proposed User, ProjectMember, Cluster, AnalysisResult, services and state machines differ from functions, JSON payloads and direct review IDs. Review date and due date use strings locally. | Agree on ID scope, date format, status, ownership, override and evidence retrieval. Keep unverified design elements marked proposed. Ömer and Eylül, 1–2 h for mapping. |
| D3 pp. 8, 10, 16, contract v0.1 and local API | The proposed 202 acknowledgement and polling are absent from the synchronous local route. Membership checks are unverified. | Align the endpoint list and payloads with integrated evidence. The job design is one way to satisfy NFR-5. Team, 1–2 h for contract review. |
| D1 p. 4, team plan, API contract and README | D1 assigns external endpoint integration to Ömer. The team plan gives the analyzer to Eylül. | Eylül owns model behavior, Ömer owns durable execution and Burak owns interaction. The updated contract describes the current demo. |

### Current interface cross-check

- The eight implemented routes, including pending status and manual recovery, appear in [API_CONTRACT.md](API_CONTRACT.md).
- The analysis response includes status, four totals, analyses, clusters and saved tasks. The UI reads the totals. Matched tasks include updates. The response does not establish how many were newly inserted.
- Contract proposals include register/login, project list/create, upload/import, job status, filtered reviews, `POST /api/projects/{id}/analysis`, task CRUD and analytics. Confirm Bearer access and 401/403 independently of the tested 404/422. Reconcile missing contract coverage for rename/deletion, membership, corrections, cluster evidence, settings and export. Paths and job payloads remain team decisions.
- Batches of ten use two workers, 20 seconds per request and one SDK attempt. The demo stores successful batches and pending IDs together on failure. Successful recovery rebuilds tasks from all analyses.
- Clustering filters non-actionable feedback, normalizes words and compares mean within-category cosine similarity against 0.40. The first qualifying task size is three. Severity sums size points (1, 2 at five, 3 at ten), rating points (2 at or below 2, 1 at or below 3), and sentiment points (2 at or below −0.7, 1 at or below −0.3). Totals of 5 and 3 begin Critical and Moderate. D2 specifies the factors. The weights and neutral score of exactly zero are implementation decisions.
- Exact review sets take precedence over strict expansions within the same category. Ambiguous matches return HTTP 409 and roll back publication. Splits, merges and partial overlaps need explicit test cases before claims of universal deduplication. Eylül and Ömer, 2–4 h for fixtures and policy. The historical 8 groups and 7 tasks on repeated data suggest a grouping risk without proving its cause.

## 7. Responsibility and release sequence

### Eylül · AI and analysis

**Demonstrable now.** The local module validates categories, score bounds and signs, nonempty summaries and response IDs, restores order, masks common contact patterns, retries some failures, groups reviews and creates prioritized tasks with source IDs. The replay uses saved data. The primary model completed the evaluation and the separate real integration run. Its availability over time and the fallback models' live performance remain unverified.

**Required before claiming D2 acceptance, in order.**

1. Keep the completed synthetic evaluation and placeholder tests as a baseline. No further labeling is outstanding for this run.
2. Integrate the tested retry path with Ömer under FR-14 and NFR-5. Preserve user corrections and verify new-only selection under FR-11.
3. Verify author metadata mapping and project deletion with Ömer and review evidence with Burak. Confirm FR-15 overrides despite US-11's lower story priority.
4. Retain the deterministic UC-02 policy and record it in the shared design review.

5. Preserve the NFR-3 failure and evaluate options against quota and correctness. Only a separate authorized benchmark can establish a new timing. NFR-30 is closed for the tested set. An independent sample could strengthen generalization evidence.
6. Refresh coverage and style evidence with Ömer after integration, retain human review of AI-assisted work and record material design choices per D1. Full release readiness depends on these checks. Assignment 3 does not demand an implementation patch.

### Ömer · Backend and data

**Local evidence.** FastAPI routes, OpenAPI, JSON persistence, task status updates and exact/expanded-set reuse work in the demo. Assignment and due date survive expansion. These checks do not exercise a user editing those fields.

**Verify first.** Obtain the integrated route inventory and tests for identity, project lifecycle, isolation, imports, duplicate reviews, scheduler, persistent states, overrides, task CRUD, evidence access, analytics and administration. Show failure recovery, project deletion, backup/restore and performance evidence. For unavailable modules use **Not Verified** until demonstrated. Start with a walkthrough and tests, 1–2 h before estimating implementation changes.

### Burak · Frontend and UX

**Local evidence.** Board loads saved cards, shows pending actions and persists button moves. Reviews and Analytics consume saved analyses. The Next.js 15.5.29 production build passed. It cannot demonstrate full UI acceptance or identify authorship of local changes.

**Verify first.** Request a walkthrough of login, projects, upload/import, review filters, failure feedback, corrections, cluster detail, source excerpts, drag and drop, manual editing, assignment, deadlines, dashboard, admin and export. Check keyboard, contrast, browsers and clicks. Allow 1–2 h for the walkthrough before allocating remaining work.

### Shared completion plan

| Order | Scope | Evidence required before closing |
|---|---|---|
| Now | D3 only | Confirm the receipt, date, links, legibility, diagram checks and identical file. Use the 2–4.25 h checklist above. |
| Next | Integrated baseline | Compare the teammates' current implementation and test evidence against each Not Verified row before assigning duplicate work. Team review, 1–2 h in addition to individual walkthroughs. |
| Then | D2 Must-have journey | Demonstrate account → project → feed or file import → new reviews → analysis or pending → eligible clusters → linked cards → saved board changes → dashboard. Include denial and outage cases. Use UC-01–03 estimates. |
| Before acceptance | Release evidence | Measure NFR-1–4, NFR-13, NFR-18, NFR-21, NFR-27–29 and NFR-32 under stated conditions. Record the NFR-3 failure until superseded. Confirm every remaining NFR and disputed story priority. |
| Before handoff | Documentation and governance | Keep the updated setup, guide, contract and results aligned after integration. Record decisions, test evidence, third-party license review and peer review per D1. Allow 1–2 h for evidence collation plus 1–3 h for license review. |

D2 also assumes a three-person semester project, no paid infrastructure, Gemini within free/student limits, Python/FastAPI, React/Next.js, APScheduler, SQLite locally and PostgreSQL 14+ in deployment. Python, FastAPI, Next.js, Gemini integration code and SQLite are present. Confirm deployment DB, scheduler, quota and contribution evidence with the team, 1–2 h. D1's process also calls for tracking material scope changes in the project workflow and SDP revision log. The feature branch has local changes. No commit, push, merge or PR was created.

App Store replies, Google Play, external trackers, native mobile apps, custom model training, voice and support tickets remain out of scope. The time estimates are planning aids. A single release total would double-count related rows and assume facts about unverified teammate work.
