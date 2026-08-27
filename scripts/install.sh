#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

python3 -m pip install --user --upgrade pip
python3 -m pip install --user -r requirements.txt

bash "${ROOT_DIR}/scripts/download_models.sh"

echo "Install complete."
