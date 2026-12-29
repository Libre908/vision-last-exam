# Airgapped Frontier Pilot & Baseline Report: `bio-otolith-age-001`

## 1. Experimental Protocol
- **Frontier Model**: `gpt-6.3-astra` with `model_reasoning_effort="xhigh"`, `web_search="disabled"`, `--ignore-user-config --sandbox workspace-write`, offline Python CV environment (`numpy`, `pillow`, `opencv-python-headless`, `scipy`) on `PATH`.
- **Airgap Isolation**: Isolated temporary workspace containing strictly `instruction.md` and the 14 standardized otolith images (`REF_01_age05.jpg`, `REF_02_age12.jpg`, `O01.jpg`–`O12.jpg`); zero `gt.json`, `recompute_gt.py`, or `evaluate.py` files present.
- **Blind Text-Only Baseline**: Identical flags and `instruction.md` in an empty temporary directory with `0` media files.
- **Pass Criterion**: Binary `{0, 1}` reward (`1` iff every specimen `O01..O12` is within `±1 year` of official IMR laboratory age AND overall `MAE <= 0.75 years`, i.e., `sum_abs_err <= 9`).

## 2. Summary Scorecard

| Run | Reward | Exact (`±0 yr`) | Within `±1 yr` | Sum Abs Err | MAE (yr) | Max Err (yr) | Kendall tau |
|---|---:|---:|---:|---:|---:|---:|---:|
| **K1 Classical CV — Unsupervised Radial Peak Counting (`p75`)** | **0** | 2 / 12 | 5 / 12 | 36 | 3.000 | — | `+0.143` |
| **K1 Classical CV — Radial 1D FFT (`loo_ridge`)** | **0** | 2 / 12 | 4 / 12 | 37 | 3.083 | — | `-0.240` |
| **K1 Classical CV — Intensity/Hist (`loo_ridge`)** | **0** | 3 / 12 | 5 / 12 | 23 | 1.917 | — | `+0.200` |
| **K1 Classical CV — Gabor + Edge (`loo_1nn`)** | **0** | 0 / 12 | 6 / 12 | 20 | 1.667 | — | `+0.491` |
| **K1 Classical CV — Combined All (`loo_ridge`)** | **0** | 1 / 12 | 4 / 12 | 26 | 2.167 | — | `+0.372` |
| **K1 Classical CV — Best Overall (Supervised LOO Geometry Ridge)** | **0** | 3 / 12 | 7 / 12 | 17 | 1.417 | — | `+0.709` |
| **Constant Median Baseline (`9 yr`)** | **0** | 1 / 12 | 4 / 12 | 28 | 2.333 | — | `0.000` |
| **Blind Text-Only (`gpt-6.3-astra xhigh`, `52 s`, 0 media)** | **0** | 1 / 12 | 2 / 12 | 32 | 2.667 | 5 | `-0.722` |
| **Airgapped Frontier (`gpt-6.3-astra xhigh`, `20m17s`, `58` events)** | **0** | **1 / 12** | **11 / 12** | **13** | **1.083** | **3** | **`+0.898`** |

## 3. Per-Specimen Breakdown (`gpt-6.3-astra xhigh` vs Blind vs IMR Ground Truth)

| Specimen | IMR Fish ID | Fish Length (cm) | IMR GT Age (yr) | Frontier Pred | Frontier Signed Err | Blind Pred | Blind Signed Err |
|---|---:|---:|---:|---:|---:|---:|---:|
| `O01` | `57275` | `87.0` | **11** | 12 | `+1` | 8 | `-3` |
| `O02` | `40703` | `76.0` | **6** | 7 | `+1` | 9 | `+3` |
| `O03` | `45873` | `92.0` | **13** | 10 | **`-3`** | 8 | `-5` |
| `O04` | `34112` | `73.0` | **7** | 8 | `+1` | 9 | `+2` |
| `O05` | `99423` | `87.0` | **10** | 9 | `-1` | 8 | `-2` |
| `O06` | `92746` | `69.0` | **5** | 6 | `+1` | 9 | `+4` |
| `O07` | `23780` | `96.0` | **12** | 11 | `-1` | 9 | `-3` |
| `O08` | `89729` | `86.0` | **8** | 9 | `+1` | 8 | `0` |
| `O09` | `39332` | `77.0` | **9** | 9 | `0` | 8 | `-1` |
| `O10` | `76295` | `64.0` | **5** | 6 | `+1` | 9 | `+4` |
| `O11` | `66664` | `104.0` | **11** | 10 | `-1` | 8 | `-3` |
| `O12` | `33213` | `66.0` | **7** | 8 | `+1` | 9 | `+2` |

## 4. Error-Margin & Failure Attribution Analysis
- **Zero systematic convention offset (`mean signed error = +0.08 yr`)**: Calibration references `REF_01_age05.jpg` and `REF_02_age12.jpg` anchored the counting convention cleanly.
- **Bidirectional biological microstructure breakdown**: Even after `20m17s` and 58 events writing custom Python polar-unwrapping (`polar.py`), log-contrast stretching (`detail.py`), and Gaussian radial-profile comparison scripts, `gpt-6.3-astra xhigh` exhibited two classic sclerochronology failure modes:
  1. **Juvenile false-check & split-doublet overcounting**: Overcounted **6/6** younger specimens (`ages 5–8`: `O06, O10, O02, O04, O12, O08`) by `+1 year` each.
  2. **Outer spawning-zone rim compression undercounting**: Undercounted **4/5** older specimens (`ages 10–13`: `O05, O11, O07, O03`) by `-1` to `-3 years`, collapsing three tightly packed outer winter annuli on crisp specimen `O03` (`13` vs `10`).
- **Clear perceptual signal (not noise)**: Strong positive rank concordance (`Kendall tau = +0.898` vs blind `-0.722` and unsupervised radial peak counting `+0.143`) confirms that the physical annuli in all 14 cross-sections are genuinely legible while exact biological ring discrimination defeats frontier multimodal + code-execution agents (`1/12` exact, `sum_abs_err = 13 > 9`, `max_err = 3 > 1`).

## 5. Solvability Reason
- **Decisive visual regions**: In every `1280×960` transmitted-light transverse cross-section, concentric alternating bright opaque summer growth zones and dark translucent winter annuli are cleanly resolved from the central nucleus (`core`) out across the ventral/dorsal lobes and proximal margin; the two spring-spawning calibration references (`REF_01_age05.jpg` at 5 yr and `REF_02_age12.jpg` at 12 yr) anchor the exact core-to-margin counting convention with zero seasonal ambiguity.
- **Derivation chain**: A trained fisheries sclerochronologist traces each continuous dark translucent winter band circumferentially around the growth lobes (especially along the wider ventral axis and sulcal margin), rejecting discontinuous juvenile false checks and tightly paired intra-annual split doublets while resolving the narrower, regularly spaced outer spawning zones near the rim in 9–13 year old fish.
- **Tolerance calibration**: Requiring every specimen within `±1 year` AND overall `MAE <= 0.75 years` (`sum_abs_err <= 9` across 12 fish) aligns with documented IMR multi-reader Northeast Arctic cod consensus precision (`~80–85%` exact `±0 yr`, `~98%` within `±1 yr`, `MAE ~ 0.15–0.20 yr`), while cleanly rejecting random guessing (`P < 2×10^-6`), all 16 classical CV/geometry baselines (`best MAE = 1.42 yr`), blind text-only guessing (`MAE = 2.67 yr`), and airgapped `gpt-6.3-astra xhigh` (`1/12` exact, `MAE = 1.083 yr`, `max_err = 3 yr`).
