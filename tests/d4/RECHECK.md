> **D4 integration update · 16 December 2026.** Use the [current validation and sign-in guide](README.md). The earlier snapshot below predates the fixes.

# D4 backend revalidation · 16 December 2026

This historical protocol uses the earlier test snapshot. For the integrated build, follow [README.md](README.md). Its original test files and thresholds are unchanged. Run the candidate checks below from a separate checkout of 14a561219d338cce35abb25b32116dcb9aa9e836 with the D4 tests present. The baseline checkout is 1d03f9ea542e921d96cbe7806f5760939ba223a0 with the original test files. Never overlay the relational app onto the demo database.

Set BASE to the absolute path of the baseline checkout. ZIP_ROOT must point to the extracted backend archive containing backend and data. Use Python 3.14 and a disposable virtual environment with the original backend dependencies, SQLAlchemy 2.1.10 and coverage 7.18.0. The candidate dropped the Google SDK from its manifest. The pre-existing dev test environment still supplies it for offline imports.

## Isolated test protocol

The commands below include failing acceptance tests. Run them independently and keep the exit codes. No live inference is needed. Each command assumes a clean candidate checkout without .env files.

```bash
unset DATABASE_URL GEMINI_API_KEY GOOGLE_API_KEY
export PYTHON_DOTENV_DISABLED=1 PYTHONDONTWRITEBYTECODE=1
work="$(mktemp -d)"
export REVIEWPULSE_DB="$work/local.db"
python -m pytest -q --tb=short backend/tests/acceptance_auth.py
python -m pytest -q -s --tb=short tests/d4/recheck_auth.py
python -m pytest -v --no-header --tb=short "$BASE/tests/d4/zip_contract.py"
mkdir -p "$work/matched/data"
git archive 14a5612 backend | tar -xf - -C "$work/matched"
cp "$ZIP_ROOT/data/sample_reviews.json" "$ZIP_ROOT/data/sample_tasks.json" "$work/matched/data/"
(cd "$work/matched" && python -m pytest -v --no-header --tb=short "$BASE/tests/d4/zip_contract.py")
(cd "$ZIP_ROOT" && python -m pytest -p no:cacheprovider -v --no-header --tb=short "$BASE/tests/d4/zip_contract.py")
python -m pytest -q -s --tb=short tests/d4/recheck_links.py
python -m pytest -q --tb=short backend/tests/test_database.py
COVERAGE_FILE="$work/.coverage" bash tests/d4/run_components.sh
```

S01 first encounters an unavailable SQLite helper. The relational test uses the original methods, URLs, missing credentials and 401 expectation with a full database snapshot. Report the four 404s as missing routes. S02 exercises the additional three methods using the same policy. This results in seven active routes without the expected authorization and four unavailable operations.

The unmodified archive checks read the baseline pipeline from BASE and exercise the app in the current directory. Z01 and Z03 expect the original three-review fixture. The native input contains 20 reviews. Z04 uses the native pipeline, all 20 rows and fixed labels for the first three to reach the actual POST. Z05 is a positive control with deliberately established database relations. It does not close the POST defect.

The same 55 unit tests are used for both coverage runs. The broader regression, API and frontend suites were conditional on authorization and link preservation. They remain unverified on the candidate. Run them only after those checks pass. The current seed test stops at its first assertion about the review count.

## Local Locust reproduction

Install Locust 2.48.0 separately. The same task-reading client executes on both snapshots. Only the candidate setup needs the relational runner. Provide an unused output directory and a free loopback port 18764.

```bash
LOCUST_BIN="$(command -v locust)" python tests/performance/run_relational_load.py "$work/load"
```

The runner checks the full warm-up payload, then the client validates IDs, status and link counts on all timed requests. Accept only zero failures and p95 under 500 ms per level. Keep the HTTP run separate from NFR-3.
