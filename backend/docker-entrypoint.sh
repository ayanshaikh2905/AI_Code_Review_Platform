#!/bin/sh
set -e

# Apply database migrations before starting the API. Only one service (the API) should set
# RUN_MIGRATIONS=true so workers don't race to migrate the same database.
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo "Applying database migrations..."
    alembic upgrade head
fi

exec "$@"
