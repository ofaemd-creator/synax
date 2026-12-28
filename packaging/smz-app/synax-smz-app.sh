#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/smz_folder_app.py" ]; then
  APP_PY="$SCRIPT_DIR/smz_folder_app.py"
else
  APP_PY="$SCRIPT_DIR/../../src/synax/smz_folder_app.py"
fi
exec python3 "$APP_PY" "$@"
