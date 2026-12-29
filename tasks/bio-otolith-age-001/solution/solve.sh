#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"

cat <<'EOF' > "${WORKSPACE_DIR}/answer.json"
{
  "ages": {
    "O01": 11,
    "O02": 6,
    "O03": 13,
    "O04": 7,
    "O05": 10,
    "O06": 5,
    "O07": 12,
    "O08": 8,
    "O09": 9,
    "O10": 5,
    "O11": 11,
    "O12": 7
  }
}
EOF
