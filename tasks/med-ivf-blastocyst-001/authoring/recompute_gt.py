#!/usr/bin/env python3
"""
Independently recompute tests/gt.json and verify pixel-exact asset fidelity
for med-ivf-blastocyst-001 directly from the raw Figshare archive
(Blastocyst_Dataset.zip, doi:10.6084/m9.figshare.20123153.v3).

Run via:
  uv run --with openpyxl --with pillow --with numpy python3 authoring/recompute_gt.py \
      --zip /Users/libre/code/vle-candidates/08-ivf-blastocyst/raw/Blastocyst_Dataset.zip
"""
from __future__ import annotations

import argparse
import io
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import openpyxl
from PIL import Image

GRADE_MAP = {"0": "A", "1": "B", "2": "C", "ND": "ND"}
VOTE_RE = re.compile(r"^(\d+)/(\d+)$")


def parse_votes(s: str) -> tuple[int, int] | None:
    m = VOTE_RE.match(s.strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--zip",
        default="/Users/libre/code/vle-candidates/08-ivf-blastocyst/raw/Blastocyst_Dataset.zip",
        help="Path to raw Figshare Blastocyst_Dataset.zip archive",
    )
    args = ap.parse_args()

    task_dir = Path(__file__).resolve().parent.parent
    manifest = json.loads((task_dir / "authoring" / "case_manifest.json").read_text(encoding="utf-8"))
    committed_gt = json.loads((task_dir / "tests" / "gt.json").read_text(encoding="utf-8"))

    with zipfile.ZipFile(args.zip, "r") as zf:
        wb = openpyxl.load_workbook(io.BytesIO(zf.read("Gardner_test_gold.xlsx")), data_only=True)
        ws = wb["Sheet1"]
        rows = {str(r[0]).strip(): r for r in list(ws.iter_rows(values_only=True))[1:] if r[0]}

        recomputed: dict[str, dict[str, object]] = {}
        seen_patients: set[str] = set()

        for entry in manifest:
            eid = entry["embryo_id"]
            src = entry["source_image"]
            patient = src.split("_")[0]
            assert patient not in seen_patients, f"Duplicate patient detected: {patient}"
            seen_patients.add(patient)

            assert src in rows, f"{src} missing from Gardner_test_gold.xlsx"
            r = rows[src]
            exp_raw, icm_raw, te_raw = (str(x).strip() for x in r[1:4])
            ed, id_, td = (str(x).strip() for x in r[7:10])

            exp_grade = int(exp_raw) + 1
            icm_grade = GRADE_MAP[icm_raw]
            te_grade = GRADE_MAP[te_raw]

            # Verify >= 3 concordant votes on every applicable axis
            v_exp = parse_votes(ed)
            assert v_exp and v_exp[0] >= 3, f"{eid} ({src}) EXP votes < 3: {ed}"
            if exp_grade in (3, 4):
                v_icm = parse_votes(id_)
                v_te = parse_votes(td)
                assert v_icm and v_icm[0] >= 3, f"{eid} ({src}) ICM votes < 3: {id_}"
                assert v_te and v_te[0] >= 3, f"{eid} ({src}) TE votes < 3: {td}"
            else:
                assert icm_grade == "ND" and te_grade == "ND"

            # Verify pixel-exact equality between raw archive PNG and task asset PNG
            raw_im = np.array(Image.open(io.BytesIO(zf.read(f"Images/{src}"))).convert("RGB"))
            asset_im = np.array(Image.open(task_dir / "environment" / "assets" / f"{eid}.png").convert("RGB"))
            assert raw_im.shape == asset_im.shape == (384, 512, 3), f"{eid} shape mismatch"
            assert np.array_equal(raw_im, asset_im), f"{eid} pixels differ from raw archive {src}"

            recomputed[eid] = {"expansion": exp_grade, "icm": icm_grade, "te": te_grade}

    assert {"predictions": recomputed} == committed_gt, "Recomputed GT does not match tests/gt.json!"
    print(f"VERIFIED: 12/12 distinct patients, >=3 concordant votes on all applicable axes, pixel-exact match, exact gt.json match.")


if __name__ == "__main__":
    main()
