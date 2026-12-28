#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"

cat <<'EOF' > "${WORKSPACE_DIR}/answer.json"
{
  "predictions": {
    "embryo_01": {"expansion": 3, "icm": "A", "te": "A"},
    "embryo_02": {"expansion": 4, "icm": "C", "te": "C"},
    "embryo_03": {"expansion": 1, "icm": "ND", "te": "ND"},
    "embryo_04": {"expansion": 4, "icm": "A", "te": "A"},
    "embryo_05": {"expansion": 1, "icm": "ND", "te": "ND"},
    "embryo_06": {"expansion": 3, "icm": "B", "te": "B"},
    "embryo_07": {"expansion": 2, "icm": "ND", "te": "ND"},
    "embryo_08": {"expansion": 4, "icm": "A", "te": "A"},
    "embryo_09": {"expansion": 3, "icm": "A", "te": "B"},
    "embryo_10": {"expansion": 4, "icm": "A", "te": "A"},
    "embryo_11": {"expansion": 4, "icm": "A", "te": "A"},
    "embryo_12": {"expansion": 4, "icm": "A", "te": "B"}
  }
}
EOF
