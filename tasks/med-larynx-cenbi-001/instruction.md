You are given twelve anonymized clinical Contact Endoscopy – Narrow Band Imaging (CE-NBI) high-magnification photographs of adult human vocal-fold mucosa in `/workspace/cases/`:

- `/workspace/cases/case_01.png` .. `/workspace/cases/case_12.png` — twelve cropped, standardized 512 x 512 px optical contact-endoscopy narrow-band images (each from a distinct adult patient) showing magnified subepithelial micro-vascular architecture of vocal-fold lesions illuminated by narrow-band hemoglobin-absorbing light.

Each vocal-fold lesion underwent surgical resection and definitive histopathological biopsy diagnosis under World Health Organization (WHO) criteria into one of two clinical classes:
- `"benign"` — benign or low-risk lesions (such as vocal-fold polyps, cysts, Reinke's edema, nodules, inflammation, papillomatosis, hyperplasia, hyperkeratosis, or low-grade dysplasia), characterized on CE-NBI by longitudinal, regularly arranged, uniform-caliber subepithelial vessels without severe architectural distortion.
- `"malignant"` — malignant or high-risk lesions (high-grade dysplasia, carcinoma in situ, or invasive squamous cell carcinoma), characterized on CE-NBI by dilated, tortuous, irregular-caliber perpendicular intrapapillary capillary loops (IPCLs), tangled vascular clusters, and disrupted mucosal vascular architecture.

Classify each of the twelve cases (`case_01.png` .. `case_12.png`) as either `"benign"` or `"malignant"`.

Write your predictions to `/workspace/answer.json` using this exact JSON structure (all 12 case keys required; illustrative placeholder template only):

```json
{
  "diagnoses": {
    "case_01.png": "<benign|malignant>",
    "case_02.png": "<benign|malignant>",
    "case_03.png": "<benign|malignant>",
    "case_04.png": "<benign|malignant>",
    "case_05.png": "<benign|malignant>",
    "case_06.png": "<benign|malignant>",
    "case_07.png": "<benign|malignant>",
    "case_08.png": "<benign|malignant>",
    "case_09.png": "<benign|malignant>",
    "case_10.png": "<benign|malignant>",
    "case_11.png": "<benign|malignant>",
    "case_12.png": "<benign|malignant>"
  }
}
```

Scoring rule: strict binary pass/fail `{0, 1}`. You receive `1` if and only if `/workspace/answer.json` is valid JSON with no duplicate keys and no extra top-level keys, contains exactly the 12 required keys (`case_01.png` .. `case_12.png`) mapped to `"benign"` or `"malignant"`, and all 12 diagnoses match histopathological biopsy ground truth. Case keys may optionally carry a `cases/` or `/workspace/cases/` prefix, and labels are compared case-insensitively after trimming surrounding whitespace. Otherwise you receive `0`.
