#!/bin/bash
# Original 55 plus offline policy, link and schema cases. Same .coveragerc exclusions.
set -u
unset DATABASE_URL GOOGLE_API_KEY GEMINI_API_KEY
export PYTHON_DOTENV_DISABLED=1
python -m coverage run -m pytest -q --tb=short \
    backend/test_fallback.py backend/test_timeout.py backend/test_clustering.py \
    backend/test_task_generator.py backend/tests/test_retry.py \
    backend/tests/test_evidence.py backend/tests/test_privacy.py \
    backend/tests/test_d4_unit.py backend/tests/test_d4_coordinator.py backend/tests/test_unit_access.py
cases_result=$?
python -m coverage report
coverage_result=$?
echo "pytest exit $cases_result, coverage gate exit $coverage_result"
if [ "$cases_result" != 0 ]; then exit "$cases_result"; fi
exit "$coverage_result"
