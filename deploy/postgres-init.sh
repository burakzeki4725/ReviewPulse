#!/bin/sh
set -eu

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set app_password="$REVIEWPULSE_DB_PASSWORD" <<'SQL'
CREATE ROLE reviewpulse LOGIN PASSWORD :'app_password';
ALTER DATABASE reviewpulse OWNER TO reviewpulse;
ALTER SCHEMA public OWNER TO reviewpulse;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SQL
