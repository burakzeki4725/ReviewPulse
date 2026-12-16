#!/bin/bash
# Exclude the three new modules to isolate the original 94 cases.
# Verify the original selection by count in the evidence check.
python -m pytest -q backend --ignore=backend/tests/test_database.py \
  --ignore=backend/tests/test_security.py --ignore=backend/tests/test_unit_access.py
