#!/usr/bin/env bash
# Bring a standards publisher to this template's shape: setup.sh PUBLISHER [--select PLUGIN]...
set -euo pipefail
template=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
exec uv run --quiet --locked --project "$template" setup-publisher --template "$template" "$@"
