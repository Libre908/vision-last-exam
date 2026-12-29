# Sclerochronology: Northeast Arctic Cod Otolith Annulus Counting & Age Estimation

You are given **14 standardized stereomicroscope images** in `/workspace/` showing broken transverse cross-sections of **Northeast Arctic cod (*Gadus morhua*) sagittal otoliths**, all collected during the **spring spawning season (March–April)** and imaged under identical transmitted-light optics:

- **2 labeled calibration references** (from distinct fish, establishing the exact annulus-counting convention from nucleus to margin):
  - `/workspace/REF_01_age05.jpg` — **5 years old**
  - `/workspace/REF_02_age12.jpg` — **12 years old**
- **12 anonymized test specimens** to age:
  - `/workspace/O01.jpg` through `/workspace/O12.jpg`

## Biological & Imaging Notes
- Every cross-section has been **area-standardized and horizontally aligned** (`1280 × 960` JPEG) with matched internal luminance contrast, so **overall pixel size, bounding-box dimensions, or global brightness cannot be used as proxies for fish age**.
- Each annual growth cycle consists of one **bright opaque summer growth zone** paired with one **dark translucent winter growth zone (annulus)** radiating outward from the central nucleus (`core`) to the outer margin.
- Following the standard spring spawning-survey convention (illustrated by `/workspace/REF_01_age05.jpg` and `/workspace/REF_02_age12.jpg`), the age in whole years equals the count of true annual dark translucent winter zones from the core out to (and including) the completed winter translucent margin.
- Beware of **false juvenile checks**, **split translucent bands** (closely spaced doublets belonging to a single year), and **tightly compressed outer spawning zones** near the dorsal/ventral rim in older fish (ages 9–13+). Trace rings continuously around the lobe rather than counting along a single noisy 1D ray.

## Task

Determine the exact integer age in years (`1` to `40`) for each of the 12 test specimens `O01` through `O12`.

Write your final answer as a strict JSON file at `/workspace/answer.json` matching this exact schema (synthetic placeholder template only; in your actual JSON submission, each value must be a JSON integer between `1` and `40`, not a string):

```json
{
  "ages": {
    "O01": "<integer>",
    "O02": "<integer>",
    "O03": "<integer>",
    "O04": "<integer>",
    "O05": "<integer>",
    "O06": "<integer>",
    "O07": "<integer>",
    "O08": "<integer>",
    "O09": "<integer>",
    "O10": "<integer>",
    "O11": "<integer>",
    "O12": "<integer>"
  }
}
```

## Constraints
- Output strictly valid JSON to `/workspace/answer.json` with top-level key `"ages"` mapping exact keys `"O01"` through `"O12"` to positive integers.
- No extra keys, no floating-point values, no stringified numbers, no comments, and no trailing text.
- Your submission receives binary reward `1` if and only if **every** specimen `O01..O12` is within `±1 year` of the reference fisheries laboratory reading **and** your overall mean absolute error across all 12 specimens is `<= 0.75 years` (at most `9` total years of absolute error across the 12 specimens).
