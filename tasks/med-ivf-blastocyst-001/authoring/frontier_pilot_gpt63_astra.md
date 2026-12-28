# Airgapped Frontier Pilot Log — `med-ivf-blastocyst-001` (`gpt-6.3-astra xhigh`)

## Current Hardened Set (`>= 3` Concordant Votes Per Axis; `embryo_05 = 306_02.png`, `embryo_08 = 412_02.png`)

### Run Configuration
- **Date**: 2026-12-28 (UTC+8)
- **Model**: `gpt-6.3-astra` (`model_reasoning_effort="xhigh"`)
- **Airgap Enforcement**: `web_search="disabled"`, isolated temp workspace containing **only** `embryo_01.png..embryo_12.png` (zero `tests/`, `gt.json`, `solution/`, `authoring/`), `ZDOTDIR` emptied and `PATH` restricted to `/tmp/vle_pilot_cv_venv/bin:/usr/bin:/bin` (blocking all browser/network utilities). Note: the 3 regex hits in `codex_events.jsonl` were internal Codex CLI Rust `rustls` reconnect URLs during transient API transport retries, with zero external tool or browser calls executed by the agent.
- **Elapsed Time**: `2325 s` (includes transient API reconnect backoff; clean valid JSON produced)
- **Replayable Answer File**: `authoring/frontier_answer_gpt63_astra_xhigh.json`
- **Output Validity**: Valid UTF-8 JSON matching exact required schema (`status = "ok"`, `invalid_entries = []`).

### Grading Result
- **Binary Reward**: **`0`** (`passed = false`)
- **Exact Full-Embryo Matches**: **`7 / 12` (`58.3%`)**
- **Component Accuracy**: **`28 / 36` (`77.8%`)**
  - Expansion Stage (`1..4`): **`10 / 12`** (`83.3%`)
  - Inner Cell Mass (`A/B/C/ND`): **`8 / 12`** (`66.7%`)
  - Trophectoderm (`A/B/C/ND`): **`10 / 12`** (`83.3%`)

### Per-Case Failure Breakdown (Hardened Set)

| Embryo ID | Source Image | Gold Consensus (Votes) | `gpt-6.3-astra xhigh` Prediction | Result | Failure Mode |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `embryo_01` | `0008_01.png` | `3AA` (`5/5, 4/5, 4/5`) | `2ND` | FAIL | Under-staged full blastocoel filling (`3 -> 2`), causing cascade `ND/ND` |
| `embryo_02` | `512_01.png` | `4CC` (`5/5, 4/5, 3/4`) | `4BC` | FAIL | Over-graded severely degraded Grade C ICM (`C -> B`) |
| `embryo_03` | `0073_01.png` | `1ND` (`4/4, ND, ND`) | `1ND` | PASS | Exact match |
| `embryo_04` | `0057_01.png` | `4AA` (`5/5, 5/5, 5/5`) | `4AA` | PASS | Exact match |
| `embryo_05` | `306_02.png` | `1ND` (`4/4, ND, ND`) | `1ND` | PASS | Exact match |
| `embryo_06` | `0175_04.png` | `3BB` (`3/3, 3/3, 3/3`) | `3BB` | PASS | Exact match |
| `embryo_07` | `304_01.png` | `2ND` (`5/5, ND, ND`) | `1ND` | FAIL | Under-estimated blastocoel >= 50% volume threshold (`2 -> 1`, unanimous `5/5`) |
| `embryo_08` | `412_02.png` | `4AA` (`5/5, 5/5, 4/4`) | `4BA` | FAIL | Misgraded unanimous `5/5` Grade A ICM as `B` |
| `embryo_09` | `636_08.png` | `3AB` (`3/3, 3/3, 3/3`) | `3AB` | PASS | Exact match |
| `embryo_10` | `0130_01.png` | `4AA` (`4/4, 5/5, 5/5`) | `4AA` | PASS | Exact match |
| `embryo_11` | `258_03.png` | `4AA` (`4/4, 5/5, 5/5`) | `4CB` | FAIL | Misgraded unanimous `5/5` Grade A ICM & TE as `C/B` |
| `embryo_12` | `205_01.png` | `4AB` (`6/6, 5/6, 6/6`) | `4AB` | PASS | Exact match |

### Blind Text-Only Baseline (0 Images, `instruction.md` Only)
- **Model**: `gpt-6.3-astra xhigh` (`web_search="disabled"`, `81 s`, airgap audit = `0`)
- **Replayable Answer File**: `authoring/blind_text_only_answer_gpt63_astra_xhigh.json`
- **Result**: **`reward = 0`** (**`0 / 12` exact embryos**, `10 / 36` components: `EXP 6/12`, `ICM 1/12`, `TE 3/12`, predicting uniform `4BB` across all 12 cases).

### Failure Attribution
Even after writing custom Python magnification, contrast-enhancement, and zona/cavity measurement scripts inside the isolated workspace, `gpt-6.3-astra xhigh` failed on **5 of 12** high-consensus embryos (**8 component errors**, `28/36`). Notably, **every single failed embryo has `4/4` to `5/5` unanimous or `4/5` strong consensus** (`embryo_01` `5/5`, `embryo_02` `4/5`, `embryo_07` `5/5`, `embryo_08` `5/5`, `embryo_11` `5/5`), proving failure stems strictly from clinical HMC micro-perception limits rather than inter-embryologist ambiguity or formatting issues.

---

## Historical Pilot (Pre-Hardening v1 Set, 2026-12-28 01:28 UTC+8)
- Prior to replacing the two `2/2`-ICM embryos (`545_01.png` -> `306_02.png`, `399_01.png` -> `412_02.png`), airgapped `gpt-6.3-astra xhigh` (`293 s`, airgap audit = `0`) scored **`reward = 0`** (`5 / 12` exact embryos, `24 / 36` components: `EXP 9/12`, `ICM 8/12`, `TE 7/12`, `invalid_entries = []`).
