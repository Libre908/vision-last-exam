#!/usr/bin/env bash
set -uo pipefail

TESTS_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"

mkdir -p "${LOG_DIR}"
rm -f "${LOG_DIR}/reward.txt" "${LOG_DIR}/report.json"

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "ERROR: verifier Python interpreter '${PYTHON_BIN}' not found" >&2
  exit 2
fi

"${PYTHON_BIN}" "${TESTS_DIR}/evaluate.py" \
  --gt "${TESTS_DIR}/gt.json" \
  --pred "${WORKSPACE_DIR}/answer.json" \
  --reward "${LOG_DIR}/reward.txt" \
  --report "${LOG_DIR}/report.json" > "${LOG_DIR}/judge.log" 2>&1
rc=$?
cat "${LOG_DIR}/judge.log"

if [ "${rc}" -ne 0 ] || [ ! -s "${LOG_DIR}/reward.txt" ]; then
  rm -f "${LOG_DIR}/reward.txt"
  exit 2
fi

echo "reward: $(cat "${LOG_DIR}/reward.txt")"
exit 0
