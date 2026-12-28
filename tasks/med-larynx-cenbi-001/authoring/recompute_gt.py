#!/usr/bin/env python3
"""Recompute tests/gt.json from the raw CE-NBI archive and verify each case image.

Usage: python3 recompute_gt.py /path/to/Larynx_CE-NBI_Dataset.zip
Labels come from the dataset's top-level Benign/Malignant histopathology folders.
Image correspondence is checked by multi-scale normalized template matching
(requires numpy and opencv-python-headless).
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def best_match(asset, src):
    tmpl = cv2.resize(asset, (96, 96))
    best = 0.0
    h, w = src.shape
    for side in range(110, 400, 10):
        s = side / min(h, w)
        r = cv2.resize(src, (max(97, int(w * s)), max(97, int(h * s))))
        best = max(best, float(cv2.matchTemplate(r, tmpl, cv2.TM_CCOEFF_NORMED).max()))
    return best


def main():
    archive = zipfile.ZipFile(sys.argv[1])
    manifest = json.loads((HERE / "selection_manifest.json").read_text())
    gt = json.loads((TASK / "tests" / "gt.json").read_text())["diagnoses"]
    sources = [
        cv2.imdecode(np.frombuffer(archive.read(e["source_path"]), np.uint8), cv2.IMREAD_GRAYSCALE)
        for e in manifest
    ]
    ok = True
    patients = set()
    for i, e in enumerate(manifest):
        label = e["source_path"].split("/")[0].lower()
        asset = cv2.imread(str(TASK / "environment" / "assets" / "cases" / e["case"]), cv2.IMREAD_GRAYSCALE)
        scores = [best_match(asset, s) for s in sources]
        own = int(np.argmax(scores)) == i
        good = label == gt[e["case"]] and own
        ok &= good
        patients.add(e["patient"])
        print(f"{e['case']}: folder={label} gt={gt[e['case']]} match={scores[i]:.3f} own_source_best={own} {'OK' if good else 'FAIL'}")
    print(f"distinct patients: {len(patients)}")
    print("ALL OK" if ok and len(patients) == len(manifest) else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
