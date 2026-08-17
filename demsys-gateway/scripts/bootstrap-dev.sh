#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

require_command() {
  local command_name="$1"
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Missing required command: $command_name"
    return 1
  fi
}

venv_python() {
  local venv_dir="$1"
  if [[ -x "$venv_dir/bin/python" ]]; then
    printf '%s\n' "$venv_dir/bin/python"
  elif [[ -x "$venv_dir/Scripts/python.exe" ]]; then
    printf '%s\n' "$venv_dir/Scripts/python.exe"
  else
    echo "Could not find Python executable in $venv_dir" >&2
    return 1
  fi
}

require_command python
require_command docker

python - <<'PY'
import sys

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11 or newer is required")
print(f"Python {sys.version.split()[0]} OK")
PY

docker --version
docker compose version

if [[ ! -f "$ROOT_DIR/.env" ]]; then
  cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
  echo "Created .env from .env.example"
else
  echo ".env already exists; leaving it unchanged"
fi

python -m venv "$ROOT_DIR/gateway/.venv"
GATEWAY_PY="$(venv_python "$ROOT_DIR/gateway/.venv")"
"$GATEWAY_PY" -m pip install --upgrade pip
"$GATEWAY_PY" -m pip install -e "$ROOT_DIR/gateway[dev]"

python -m venv "$ROOT_DIR/receiver/.venv"
RECEIVER_PY="$(venv_python "$ROOT_DIR/receiver/.venv")"
"$RECEIVER_PY" -m pip install --upgrade pip
"$RECEIVER_PY" -m pip install -e "$ROOT_DIR/receiver[dev]"

cat <<'EOF'

Development setup complete.

Next steps:
  make up
  make mock
  make verify
EOF
