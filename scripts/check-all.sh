#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f ".venv/bin/activate" ]]; then
  source .venv/bin/activate
elif [[ -f "apps/api/.venv/bin/activate" ]]; then
  source apps/api/.venv/bin/activate
elif [[ -f "apps/api/.venv/Scripts/activate" ]]; then
  source apps/api/.venv/Scripts/activate
fi

make check
