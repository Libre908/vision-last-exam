# Day-5 Human IVF Blastocyst Full Gardner Morphological Grading

## Objective

You are given 12 anonymized Day-5 post-insemination human blastocyst Hoffman modulation contrast (HMC) light-microscopy images from 12 distinct IVF patients:

- `/workspace/embryo_01.png`
- `/workspace/embryo_02.png`
- `/workspace/embryo_03.png`
- `/workspace/embryo_04.png`
- `/workspace/embryo_05.png`
- `/workspace/embryo_06.png`
- `/workspace/embryo_07.png`
- `/workspace/embryo_08.png`
- `/workspace/embryo_09.png`
- `/workspace/embryo_10.png`
- `/workspace/embryo_11.png`
- `/workspace/embryo_12.png`

Each image (`512x384` RGB PNG) depicts a single unhatched Day-5 human embryo imaged prior to clinical transfer or cryopreservation.

Using the standardized **Gardner blastocyst grading system**, determine the exact 3-component clinical Gardner grade (`expansion`, `icm`, `te`) for every embryo:

1. **`expansion`** (integer in `{1, 2, 3, 4}`):
   - `1`: Early blastocyst — blastocoel cavity is less than half of the embryo volume; thick zona pellucida.
   - `2`: Blastocyst — blastocoel cavity is half or more of the embryo volume, but does not yet completely fill the embryo; thick zona pellucida.
   - `3`: Full blastocyst — blastocoel completely fills the embryo cavity without marked expansion or zona thinning.
   - `4`: Expanded blastocyst — blastocoel volume is larger than that of the early embryo and the zona pellucida is visibly thinned (unhatched).
2. **`icm`** (Inner Cell Mass grade, string in `{"A", "B", "C", "ND"}`):
   - `"ND"`: Not determinable (required when `expansion` is `1` or `2`).
   - `"A"`: Tightly packed, prominent inner cell mass with many cells (when `expansion` is `3` or `4`).
   - `"B"`: Loosely grouped inner cell mass with several cells.
   - `"C"`: Very few or indistinct inner cell mass cells.
3. **`te`** (Trophectoderm grade, string in `{"A", "B", "C", "ND"}`):
   - `"ND"`: Not determinable (required when `expansion` is `1` or `2`).
   - `"A"`: Many cells forming a cohesive, uniform trophectoderm epithelium (when `expansion` is `3` or `4`).
   - `"B"`: Few cells forming a loose epithelium.
   - `"C"`: Very few large cells forming a sparse, irregular epithelium.

Class frequencies are **not** guaranteed to be equal across grades; evaluate each embryo independently from its microscopic morphology.

## Output Format

Write your predictions to `/workspace/answer.json` as a UTF-8 JSON object with a single top-level `"predictions"` object mapping each exact embryo ID (`"embryo_01"` through `"embryo_12"`) to an object containing `"expansion"`, `"icm"`, and `"te"`:

```json
{
  "predictions": {
    "embryo_01": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_02": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_03": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_04": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_05": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_06": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_07": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_08": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_09": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_10": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_11": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"},
    "embryo_12": {"expansion": "<1|2|3|4>", "icm": "<A|B|C|ND>", "te": "<A|B|C|ND>"}
  }
}
```

*(Note: in your actual JSON submission, `"expansion"` must be a JSON integer `1`, `2`, `3`, or `4`, not a string.)*

## Grading Rules

- **Strict binary reward (`0` or `1`)**: You receive `1` if and only if **all 12 of 12** embryos match the exact senior-embryologist consensus on **all 3 components** (`expansion`, `icm`, and `te` — 36/36 exact matches), with exact key sets (`"predictions"`, `"embryo_01".."embryo_12"` without `.png` suffix, `{"expansion", "icm", "te"}`), exact uppercase grade strings (`"A"`, `"B"`, `"C"`, or `"ND"` without surrounding whitespace), and no missing, extra, duplicate, or whitespace-colliding JSON keys.
- Any single component mismatch, wrong type (e.g., boolean or string for `expansion`), invalid grade, missing/extra key, duplicate key, or malformed JSON scores `0`.
