#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

client=(ecosim-client-fmu-v2)
# in a clone the command comes from the examples project
if [ -f ../pyproject.toml ]; then
    client=(uv run --project .. ecosim-client-fmu-v2)
fi

process_ids=()
for module in house occupancy weather; do
    "${client[@]}" \
        --config-file "modules/$module/preferences.ini" \
        "$@" &
    process_ids+=("$!")
done
trap 'kill "${process_ids[@]}" 2>/dev/null || true' INT TERM

exit_status=0
for process_id in "${process_ids[@]}"; do
    # a trapped signal ends the first wait early
    wait "$process_id" || wait "$process_id" || exit_status=$?
done
exit "$exit_status"
