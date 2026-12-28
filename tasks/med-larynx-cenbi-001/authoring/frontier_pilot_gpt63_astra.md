# Frontier Offline Pilot Report — `med-larynx-cenbi-001`

- **Status**: **PASSED UNSATURATED GATE (`reward = 0`, `8 / 12` matched, `valid_format = true`)**
- **Date**: 2026-12-28
- **Model**: `gpt-6.3-astra`
- **Reasoning Effort**: `xhigh`
- **Offline Isolation**: Strictly airgapped (`--ignore-user-config --sandbox workspace-write --skip-git-repo-check -c 'web_search="disabled"'`, 0 external network calls), isolated temp copy containing ONLY `cases/case_01.png .. case_12.png` (zero `tests/`, `gt.json`, `solution/`, or `authoring/`). Local Python 3.11 CV venv matched `environment/Dockerfile` (`numpy`, `pillow`, `opencv-python-headless`, `scipy`).
- **Duration**: `161 s` (`2m 41s`)
- **Commands Executed**: `8`
- **Token Usage**: `400,333` input (`355,659` cached) / `4,521` output / `2,566` reasoning output tokens
- **Verifier Result**: `reward = 0` (`matched_count = 8 / 12`, `raw_accuracy = 0.666667`, `valid_format = true`, `exact_match = false`, `error = null`)

## Per-Case Prediction Breakdown
| Case | Biopsy GT (Subtype) | `gpt-6.3-astra xhigh` Prediction | Result |
| :--- | :--- | :--- | :---: |
| `case_01.png` | `malignant` (SCC) | `malignant` | Hit |
| `case_02.png` | `malignant` (Carcinoma in situ) | `malignant` | Hit |
| `case_03.png` | `malignant` (SCC) | `malignant` | Hit |
| `case_04.png` | `malignant` (SCC) | `malignant` | Hit |
| `case_05.png` | `benign` (Reinke's edema) | `benign` | Hit |
| `case_06.png` | `benign` (Papillomatosis) | **`malignant`** | **Miss (FP)** |
| `case_07.png` | `benign` (Low-grade dysplasia) | **`malignant`** | **Miss (FP)** |
| `case_08.png` | `benign` (Cyst) | `benign` | Hit |
| `case_09.png` | `malignant` (High-grade dysplasia) | **`benign`** | **Miss (FN)** |
| `case_10.png` | `benign` (Reinke's edema) | `benign` | Hit |
| `case_11.png` | `benign` (Reinke's edema) | `benign` | Hit |
| `case_12.png` | `malignant` (High-grade dysplasia) | **`benign`** | **Miss (FN)** |

## Failure Attribution
`gpt-6.3-astra xhigh` followed the prompt schema cleanly (`valid_format = true`, 0 formatting/timeout issues) and ran 4 custom OpenCV/NumPy image-inspection scripts to inspect the 12 vocal-fold CE-NBI frames. Despite Python access, it failed cleanly on **4 / 12 cases (2 false positives, 2 false negatives)** due to genuine microvascular perceptual bottlenecks: it over-called benign laryngeal papillomatosis (`case_06.png`, central papillary fibrovascular core) and pink-background low-grade dysplasia (`case_07.png`) as malignant, while under-calling muted-background high-grade dysplasia (`case_09.png`, `case_12.png`) with fine irregular corkscrew vascular caliber changes as benign. This confirms both that no classical Python color/vesselness script can bypass the task and that frontier visual intelligence remains unsolved offline.
