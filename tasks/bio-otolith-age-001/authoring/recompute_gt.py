#!/usr/bin/env python3
"""Deterministically recompute and verify tests/gt.json and environment/assets/*.jpg for
bio-otolith-age-001 directly from the official IMR Norway Northeast Arctic cod otolith archive
(Myers et al. 2019, DOI: 10.21335/NMDC-1826273218, CC-BY-4.0; train.tar)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import tarfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TASK_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_TAR = Path(os.environ.get("OTOLITH_RAW_TAR", "train.tar"))
ASSETS_DIR = TASK_ROOT / "environment" / "assets"
GT_PATH = TASK_ROOT / "tests" / "gt.json"
GRID_PATH = TASK_ROOT / "authoring" / "human_check_grid.png"

CANVAS_W, CANVAS_H = 1280, 960
TARGET_AREA_PX = 235000.0

REF_SPECS = [
    ("REF_01", "75123", "2.jpg", 5),
    ("REF_02", "45189", "2.jpg", 12),
]

TEST_SPECS = [
    ("O01", "57275", "2.jpg", 11),
    ("O02", "40703", "2.jpg", 6),
    ("O03", "45873", "2.jpg", 13),
    ("O04", "34112", "2.jpg", 7),
    ("O05", "99423", "2.jpg", 10),
    ("O06", "92746", "2.jpg", 5),
    ("O07", "23780", "2.jpg", 12),
    ("O08", "89729", "2.jpg", 8),
    ("O09", "39332", "2.jpg", 9),
    ("O10", "76295", "2.jpg", 5),
    ("O11", "66664", "2.jpg", 11),
    ("O12", "33213", "2.jpg", 7),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 18), b""):
            h.update(chunk)
    return h.hexdigest()


def standardize_otolith(im_bgr):
    _, mask = cv2.threshold(im_bgr[:, :, 2], 62, 255, cv2.THRESH_BINARY)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(mask)
    assert n > 1, "Failed to segment otolith"
    comp = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    omask = (lbl == comp).astype(np.uint8) * 255
    native_area = int(st[comp, cv2.CC_STAT_AREA])

    pts = np.column_stack(np.where(omask > 0))[:, ::-1].astype(np.float32)
    (cx, cy), (rw, rh), angle = cv2.minAreaRect(pts)
    if rw < rh:
        angle += 90.0
        rw, rh = rh, rw

    scale = float(np.sqrt(TARGET_AREA_PX / max(native_area, 1)))
    scale = min(scale, (CANVAS_W - 160.0) / max(rw, 1.0), (CANVAS_H - 140.0) / max(rh, 1.0))
    M = cv2.getRotationMatrix2D((cx, cy), angle, scale)
    M[0, 2] += (CANVAS_W / 2.0) - cx
    M[1, 2] += (CANVAS_H / 2.0) - cy

    border_bgr = np.median(
        np.vstack([im_bgr[:20, :].reshape(-1, 3), im_bgr[-20:, :].reshape(-1, 3)]), axis=0
    ).tolist()
    warped = cv2.warpAffine(
        im_bgr, M, (CANVAS_W, CANVAS_H),
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=border_bgr,
    )
    wmask = cv2.warpAffine(
        omask, M, (CANVAS_W, CANVAS_H),
        flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0,
    )

    lab = cv2.cvtColor(warped, cv2.COLOR_BGR2LAB).astype(np.float32)
    L = lab[:, :, 0]
    inside = wmask > 0
    p5, p95 = np.percentile(L[inside], [5.0, 95.0])
    L_norm = np.clip((L - p5) / max(p95 - p5, 1.0), 0.0, 1.0) * (224.0 - 42.0) + 42.0
    soft = cv2.GaussianBlur(wmask.astype(np.float32) / 255.0, (21, 21), 5.0)
    lab[:, :, 0] = np.clip(soft * L_norm + (1.0 - soft) * L, 0.0, 255.0)
    out_bgr = cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR)

    return out_bgr, {
        "native_area_px": native_area,
        "native_major_px": round(float(rw), 1),
        "native_minor_px": round(float(rh), 1),
        "scale_applied": round(float(scale), 4),
        "std_area_px": int(np.sum(inside)),
        "std_L_mean": round(float(np.mean(lab[:, :, 0][inside])), 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-tar", type=Path, default=DEFAULT_RAW_TAR)
    ap.add_argument("--verify", action="store_true", help="Verify existing tests/gt.json and environment/assets/*.jpg without overwriting")
    args = ap.parse_args()

    assert args.raw_tar.is_file(), f"Missing raw archive: {args.raw_tar}"
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    tf = tarfile.open(args.raw_tar, "r")
    members = {m.name: m for m in tf.getmembers() if m.isfile()}
    fish_csv_bytes = tf.extractfile(members["fish.csv"]).read()
    fish_rows = {r["fish_id"]: r for r in csv.DictReader(fish_csv_bytes.decode("utf-8").splitlines())}

    ref_meta, test_ages, test_meta = {}, {}, {}
    panels = []
    seen_fids = set()

    for is_ref, (sid, fid, fname, expected_age) in [(True, s) for s in REF_SPECS] + [(False, s) for s in TEST_SPECS]:
        assert fid not in seen_fids
        seen_fids.add(fid)
        row = fish_rows[fid]
        assert row["survey"] == "spawning"
        age = int(row["age"])
        assert age == expected_age

        member_name = f"photos/{fid}/{fname}"
        raw_bytes = tf.extractfile(members[member_name]).read()
        im_bgr = cv2.imdecode(np.frombuffer(raw_bytes, np.uint8), cv2.IMREAD_COLOR)
        assert im_bgr is not None
        out_bgr, geom = standardize_otolith(im_bgr)

        out_name = f"{sid}_age{age:02d}.jpg" if is_ref else f"{sid}.jpg"
        out_path = ASSETS_DIR / out_name
        if not args.verify:
            Image.fromarray(cv2.cvtColor(out_bgr, cv2.COLOR_BGR2RGB)).save(
                out_path, format="JPEG", quality=92, optimize=True,
            )
        else:
            assert out_path.is_file(), f"Missing packaged asset {out_path}"

        rec = {
            "fish_id": fid,
            "source_member": member_name,
            "source_sha256": sha256_bytes(raw_bytes),
            "asset_file": out_name,
            "asset_sha256": sha256_file(out_path),
            "survey": row["survey"],
            "length_cm": float(row["length_cm"]),
            "weight_g": float(row["weight_g"]) if row["weight_g"] else None,
            "age_years": age,
            **geom,
        }
        if is_ref:
            ref_meta[sid] = rec
        else:
            test_ages[sid] = age
            test_meta[sid] = rec

        if not args.verify:
            v = cv2.resize(out_bgr, (440, 330))
            cv2.rectangle(v, (0, 0), (440, 32), (0, 0, 0), -1)
            color = (0, 255, 0) if is_ref else (0, 255, 255)
            cv2.putText(v, f"{sid}: age={age} (fid={fid}, L={row['length_cm']}cm)", (6, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.56, color, 2, cv2.LINE_AA)
            panels.append(v)

    ages_arr = np.array([test_ages[s] for s in sorted(test_ages)], float)
    std_areas = np.array([test_meta[s]["std_area_px"] for s in sorted(test_ages)], float)
    std_Ls = np.array([test_meta[s]["std_L_mean"] for s in sorted(test_ages)], float)

    gt_doc = {
        "task_id": "bio-otolith-age-001",
        "source_dataset": "IMR Norway Northeast Arctic Cod Otoliths (Myers et al. 2019, DOI: 10.21335/NMDC-1826273218, CC-BY-4.0)",
        "fish_csv_sha256": sha256_bytes(fish_csv_bytes),
        "tolerance_years": 1,
        "max_mae_years": 0.75,
        "max_mae_numerator": 3,
        "max_mae_denominator": 4,
        "diagnostics": {
            "r_age_std_area": round(float(np.corrcoef(ages_arr, std_areas)[0, 1]), 4),
            "r_age_std_L_mean": round(float(np.corrcoef(ages_arr, std_Ls)[0, 1]), 4),
        },
        "ages": test_ages,
        "references": ref_meta,
        "specimens": test_meta,
    }

    if args.verify:
        existing = json.loads(GT_PATH.read_text(encoding="utf-8"))
        assert existing == gt_doc, "Mismatch between recomputed GT and packaged tests/gt.json!"
        print("VERIFIED: recomputed GT and all 14 asset SHA-256 digests match tests/gt.json 100%.")
    else:
        while len(panels) < 16:
            panels.append(np.zeros_like(panels[0]))
        grid = np.vstack([np.hstack(panels[i:i + 4]) for i in range(0, 16, 4)])
        cv2.imwrite(str(GRID_PATH), grid)
        GT_PATH.write_text(json.dumps(gt_doc, indent=2, ensure_ascii=True, allow_nan=False) + "\n", encoding="utf-8")
        print(f"Recomputed {GT_PATH}, {GRID_PATH}, and 14 JPEGs in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
