#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODELS_DIR="${ROOT_DIR}/models"
LEARNOPENCV_BASE="https://raw.githubusercontent.com/spmallick/learnopencv/master/AgeGender"

mkdir -p "${MODELS_DIR}"

download_if_missing() {
  local url="$1"
  local destination="$2"

  if [[ -f "${destination}" ]]; then
    echo "Already present: ${destination}"
    return
  fi

  echo "Downloading ${destination}..."
  curl -fsSL "${url}" -o "${destination}"
}

download_if_missing \
  "https://www.dropbox.com/s/xfb20y596869vbb/age_net.caffemodel?dl=1" \
  "${MODELS_DIR}/age_net.caffemodel"
download_if_missing \
  "${LEARNOPENCV_BASE}/age_deploy.prototxt" \
  "${MODELS_DIR}/age_deploy.prototxt"
download_if_missing \
  "https://www.dropbox.com/s/iyv483wz7ztr9gh/gender_net.caffemodel?dl=1" \
  "${MODELS_DIR}/gender_net.caffemodel"
download_if_missing \
  "${LEARNOPENCV_BASE}/gender_deploy.prototxt" \
  "${MODELS_DIR}/gender_deploy.prototxt"

echo "Model files ready in ${MODELS_DIR}"
