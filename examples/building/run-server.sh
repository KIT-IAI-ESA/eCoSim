#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

server=(ecosim-server)
# in a clone the command comes from the examples project
if [ -f ../pyproject.toml ]; then
    server=(uv run --project .. ecosim-server)
fi

exec "${server[@]}" \
    --server-config server/preferences.ini \
    --simulation-config server/simulation.json \
    --steps 100 \
    --database-schema temp_schema \
    --database-drop-existing-schema \
    "$@"
