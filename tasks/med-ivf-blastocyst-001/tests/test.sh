#!/usr/bin/env bash
# Harbor verifier entry for med-ivf-blastocyst-001.
# Writes strict binary reward {0, 1} to /logs/verifier/reward.txt and diagnostics to /logs/verifier/report.json.
#   exit 0 = judged (reward written); exit 2 = verifier runtime error.
set -uo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"

mkdir -p "${LOG_DIR}"
rm -f "${LOG_DIR}/reward.txt" "${LOG_DIR}/report.json"

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "verifier error: ${PYTHON_BIN} is not installed" | tee "${LOG_DIR}/judge.log"
  exit 2
fi

"${PYTHON_BIN}" "${SCRIPT_DIR}/evaluate.py" \
  --gt "${SCRIPT_DIR}/gt.json" \
  --pred "${WORKSPACE_DIR}/answer.json" \
  --reward "${LOG_DIR}/reward.txt" \
  --report "${LOG_DIR}/report.json" > "${LOG_DIR}/judge.log" 2>&1
code=$?
cat "${LOG_DIR}/judge.log"

if [ "${code}" -ne 0 ] || [ ! -s "${LOG_DIR}/reward.txt" ]; then
  rm -f "${LOG_DIR}/reward.txt"
  echo "verifier error: evaluate.py exited with code ${code}"
  exit 2
fi

echo "reward: $(cat "${LOG_DIR}/reward.txt")"
exit 0
