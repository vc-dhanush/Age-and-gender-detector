#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

python3 -m pip install --user --upgrade pip
python3 -m pip install --user -r backend/requirements.txt

cd frontend
npm install
npm run build

python3 "${ROOT_DIR}/scripts/generate_demo_assets.py"

echo "Install complete."
