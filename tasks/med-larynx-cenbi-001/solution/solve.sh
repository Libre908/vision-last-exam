#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "diagnoses": {
    "case_01.png": "malignant",
    "case_02.png": "malignant",
    "case_03.png": "malignant",
    "case_04.png": "malignant",
    "case_05.png": "benign",
    "case_06.png": "benign",
    "case_07.png": "benign",
    "case_08.png": "benign",
    "case_09.png": "malignant",
    "case_10.png": "benign",
    "case_11.png": "benign",
    "case_12.png": "malignant"
  }
}
EOF
