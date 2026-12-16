> **D4 integration update · 16 December 2026.** Use the [current validation and sign-in guide](README.md). The earlier snapshot below predates the fixes.

# D4 execution design

Baseline: origin/dev 1d03f9e. Use separate processes for the SQLAlchemy archive and current API. Never combine their fixtures, schemas or counts. Do not run the paid provider.

| ID | Feature | Scenario | Steps | Expected result |
|---|---|---|---|---|
| U01 | Batch assembly | Out-of-order and partially failed work | Stub processing, return an ordered result or fail one batch | Original IDs preserved, only failed IDs queued for recovery |
| U02 | Parser | Exact cover and malformed results | Reorder rows, duplicate a row, omit a row, break score sign | Ordered output or validation error |
| U03 | Privacy | Contact and nickname | Mask an alias and contact data beside a version number | Remove identifiers, preserve app version |
| U04 | Clustering | Boundaries | Compare same and different categories, include vague evidence | Separate categories and exclude empty evidence |
| U05 | Generation | Three distinct links | Vary two, duplicate and three IDs | Emit one actionable card only at threshold |
| U06 | Recovery | Transient and permanent provider outcomes | Mock provider and clock, force failures | Respect backoff, fallback and ceiling |
| A01 | Health | Read status and unsupported write | GET and POST health | Demo OK and 405 |
| A02 | Reviews | Validate sample scope | GET project 1 and missing project | 20 synthetic rows and 404 |
| A03 | Tasks | Read before and after analysis | GET, run mocked job, GET | No seed then one linked card |
| A04 | Status | Move, invalid or missing task | PATCH and reread | 200 saved, 422, 404 |
| A05 | Analyze | Valid, unavailable, busy | POST with mocked success, missing key or lock | 200, 503, 409 |
| A06 | Analyses | Snapshot and empty state | GET before and after success | Empty then 20 distinct analyses |
| A07 | Pending | Outage and recovery | Fail one batch, inspect IDs | Only ten affected IDs pending |
| A08 | Retry | Idle, retry, invalid snapshot | POST three recovery states | No call when idle, restore or 409 |
| S01 | Session | Missing credentials | Send four GETs, valid PATCH and POST without JWT | 401 with no mutation per NFR-7. Report failures independently |
| L01 | Task reads | Concurrent users | Warm a disposable four-card SQLite board. Run 1/10/25/50 fixed users, 0.1 s think time, 20 s per level after spawn | D4 local target p95 below 500 ms and zero failures at each level. This is not the NFR-2 write or NFR-3 inference test |

Full release cases are maintained in the editable report. The numbers in this design are expectations. Use recorded logs for results.

Additional cases after the first coverage and compatibility checks

| ID | Feature | Scenario | Steps | Expected result |
|---|---|---|---|---|
| U07 | Retry coordinator | Stale snapshot, recovered rows, failed publish | Stub repository, analyzer and builder separately | Reject stale calls, restore ID order, release lock on failure |
| B01 | Browser | Verify source, filters and upload boundary | Open card, filter by category, choose invalid then valid file | Exact text, 7 of 20, validation then disabled upload on demo |
| Z01 | ZIP | Project validation and separation | Create project, list both, submit invalid body | 201, correct scope, 422 |
| Z02 | ZIP | Task lifecycle | Create, move, reread, try invalid status and project | 201, saved, 422, 404 |
| Z03 | Contract | Send ZIP reviews through offline dev pipeline | Transfer JSON only, compare generated card with ZIP manual POST | Verify review compatibility and separately identify any loss of links |
