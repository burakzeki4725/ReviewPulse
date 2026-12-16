# ReviewPulse D4 integration • 16 December 2026

This checkout is based on PR #11 at 14a5612, whose parent is dev at 1d03f9e. The integrated source and tests are on `feature/d4-backend-integration`. [RECHECK.md](RECHECK.md) records the earlier candidate. The commands below apply to this integration.

## Validation from the repository root

Use Python 3.14, Node.js and Chrome. In a new checkout of the integration branch run these commands once from the repository root.

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt playwright==1.66.0
(cd frontend && npm ci)
```

For an existing installation start here. Use a disposable checkout with no production database or credentials.

```bash
source .venv/bin/activate
unset DATABASE_URL GEMINI_API_KEY GOOGLE_API_KEY REVIEWPULSE_DEMO_PASSWORD
export PYTHON_DOTENV_DISABLED=1
python -m coverage run -m pytest -q
python -m coverage report
bash tests/d4/run_original.sh
COVERAGE_FILE="$(mktemp -d)/.coverage" bash tests/d4/run_components.sh
python -m pytest -v backend/tests/acceptance_auth.py tests/d4/recheck_auth.py
python -m pytest -v tests/d4/zip_contract.py tests/d4/recheck_links.py
```

The isolated unit selection uses its own coverage file. The default 128 include the 94 original cases, three relational cases, 11 security tests and 20 new isolated tests. Explicit JWT and ZIP runs include overlapping checks. Never sum these counts. Regression HTTP clients receive signed credentials for the disposable owner. Separate tests exercise real registration and login, denial, expiry, role changes, inactive accounts and lockout. No test overrides the authentication dependency.

The ZIP contract reads the original synthetic input pair in tests/d4/fixtures. An explicit D4_ZIP_DATA directory can supply the same original files. No external application checkout is required. The function that generates deterministic labels uses no network.

## Browser and local HTTP performance

Build the frontend for the dedicated smoke API, then start the production web server.

```bash
cd frontend
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 NEXT_TELEMETRY_DISABLED=1
./node_modules/.bin/tsc --noEmit
npm run build
./node_modules/.bin/tsc --noEmit
./node_modules/.bin/next start --hostname 127.0.0.1 --port 3001
```

From the repository root in a second terminal run the following. The browser test supplies its own temporary API and random login. Port 8001 must be free. Stop Next after testing.

```bash
PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m backend.tests.browser_smoke
```

Locust 2.48.0 runs in a separate environment. Use an unused output directory and free loopback port 18764.

```bash
work="$(mktemp -d)"
python3.14 -m venv "$work/load"
"$work/load/bin/python" -m pip install locust==2.48.0
LOCUST_BIN="$work/load/bin/locust" .venv/bin/python tests/performance/run_load.py "$work/results"
cat "$work/results/summary.csv"
```

The runner creates a disposable database, signs in once, validates a warm-up and measures authenticated reads only. Login, password hashing and inference are outside the timed request. Never reuse the ephemeral test credentials.

## Interactive access

For a fresh local test database, supply REVIEWPULSE_DEMO_PASSWORD before first startup. Use at least eight characters with a digit and a letter, up to 72 UTF-8 bytes. Only a bcrypt hash is stored. A previously seeded account is never reset by startup. Without the variable the synthetic owner has no usable password. Do not point this build at an earlier database. No data migration is included.

The example below is for Bash in a terminal with echo suppression. It starts a separate, offline local API without a Gemini key. For the interactive UI start Next on port 3001 as above and use pm@reviewpulse.local with the password you entered. The automated smoke is the supported offline analysis demonstration.

```bash
(
  unset DATABASE_URL GOOGLE_API_KEY GEMINI_API_KEY
  export PYTHON_DOTENV_DISABLED=1
  export REVIEWPULSE_DB="$(mktemp -d)/interactive.db"
  read -rs -p 'New demo password  ' REVIEWPULSE_DEMO_PASSWORD
  export REVIEWPULSE_DEMO_PASSWORD
  .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
)
```

The default signing key is random and process-local. Sessions expire after 24 hours or on a restart with a fresh key. For persistent sessions use a distinct server-only REVIEWPULSE_JWT_SECRET with at least 32 random bytes. A browser tab stores its bearer in sessionStorage. Signing out clears that tab. Project membership and active state are checked against SQL on every protected request. Use HTTPS for deployment.
