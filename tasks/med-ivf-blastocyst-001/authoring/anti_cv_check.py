#!/usr/bin/env python3
"""
Anti-CV & Anti-Shortcut Heuristic Audit for med-ivf-blastocyst-001.

Tests whether classical image features (intensity, contrast, edge density,
Laplacian variance, Hough circle radius, FFT radial energy, Otsu foreground area,
filesize, and standardized leave-one-out 1-NN) can recover exact 3-component
Gardner grades (expansion, icm, te) across the 12 Day-5 blastocysts.

Run via:
  uv run --with opencv-python-headless --with numpy python3 authoring/anti_cv_check.py
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np


def extract_features(img_path: Path) -> dict[str, float]:
    img = cv2.imread(str(img_path))
    assert img is not None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)

    edges = cv2.Canny(gray.astype(np.uint8), 50, 150)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_32F).var())

    blur = cv2.GaussianBlur(gray.astype(np.uint8), (9, 9), 2)
    circles = cv2.HoughCircles(
        blur, cv2.HOUGH_GRADIENT, dp=1.2, minDist=100, param1=80, param2=30, minRadius=45, maxRadius=185
    )
    hough_r = float(circles[0, 0, 2]) if circles is not None else 0.0

    f = np.abs(np.fft.fftshift(np.fft.fft2(gray - gray.mean())))
    h, w = gray.shape
    yy, xx = np.ogrid[:h, :w]
    rr = np.sqrt((yy - h / 2) ** 2 + (xx - w / 2) ** 2)
    high_ratio = float(f[rr > 30].sum() / (f.sum() + 1e-9))

    _, otsu = cv2.threshold(gray.astype(np.uint8), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    fg_ratio = float(np.mean(otsu > 0))

    return {
        "mean_gray": float(gray.mean()),
        "std_gray": float(gray.std()),
        "lap_var": lap_var,
        "edge_density": float(np.mean(edges > 0)),
        "hough_radius": hough_r,
        "fft_high_ratio": high_ratio,
        "otsu_fg_ratio": fg_ratio,
        "filesize": float(img_path.stat().st_size),
    }


def eval_loo_1nn(X: np.ndarray, y: list[str]) -> int:
    mu = X.mean(axis=0)
    sd = np.where(X.std(axis=0) > 1e-9, X.std(axis=0), 1.0)
    Z = (X - mu) / sd
    correct = 0
    for i in range(len(y)):
        dists = np.linalg.norm(Z - Z[i], axis=1)
        dists[i] = np.inf
        if y[int(np.argmin(dists))] == y[i]:
            correct += 1
    return correct


def main() -> None:
    task_dir = Path(__file__).resolve().parent.parent
    gt_map = json.loads((task_dir / "tests" / "gt.json").read_text(encoding="utf-8"))["predictions"]
    keys = sorted(gt_map.keys())
    y_full = [f"{gt_map[k]['expansion']}{gt_map[k]['icm']}{gt_map[k]['te']}" for k in keys]
    y_exp = [str(gt_map[k]["expansion"]) for k in keys]

    feats = [extract_features(task_dir / "environment" / "assets" / f"{k}.png") for k in keys]
    feat_names = list(feats[0].keys())

    print("=== Per-Feature Standardized LOO 1-NN Probe (Full Gardner Code, 12 embryos) ===")
    any_solved = False
    for name in feat_names:
        col = np.array([[f[name]] for f in feats], dtype=np.float64)
        acc_full = eval_loo_1nn(col, y_full)
        acc_exp = eval_loo_1nn(col, y_exp)
        rew = 1 if acc_full == len(y_full) else 0
        if rew == 1:
            any_solved = True
        print(f"  {name:16s}: full={acc_full:2d}/12, exp_only={acc_exp:2d}/12 -> binary_reward={rew}")

    X = np.array([[f[n] for n in feat_names] for f in feats], dtype=np.float64)
    all_full = eval_loo_1nn(X, y_full)
    all_exp = eval_loo_1nn(X, y_exp)
    all_rew = 1 if all_full == len(y_full) else 0

    print(f"\n=== Multi-Feature Standardized LOO 1-NN ===")
    print(f"  Full 3-comp exact : {all_full}/12 -> binary_reward={all_rew}")
    print(f"  Expansion only    : {all_exp}/12")
    print(f"  Random guess prob : {20**(-12):.3e} (20 valid Gardner grades^12)")
    print(f"  Overall Anti-CV   : {'PASS (all heuristics reward=0)' if not any_solved and all_rew == 0 else 'FAIL'}")


if __name__ == "__main__":
    main()
