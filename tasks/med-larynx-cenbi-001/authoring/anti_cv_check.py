#!/usr/bin/env python3
"""Anti-CV heuristic & classical feature audit for med-larynx-cenbi-001.

Verifies that simple RGB/HSV/Lab color statistics, Laplacian sharpness, FFT energy,
Hessian/Frangi-like vesselness proxies, edge density, and standardized LOO 1-NN
classifiers CANNOT solve all 12/12 cases (all must score binary reward = 0).
"""
import json
from pathlib import Path
import cv2
import numpy as np

TASK_DIR = Path(__file__).resolve().parent.parent
CASE_DIR = TASK_DIR / "environment" / "assets" / "cases"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def frangi_proxy(gray: np.ndarray, sigma: float = 2.0) -> tuple[float, float]:
    k = int(6 * sigma) | 1
    blur = cv2.GaussianBlur(gray.astype(np.float32), (k, k), sigma)
    dxx = cv2.Sobel(blur, cv2.CV_32F, 2, 0, ksize=3)
    dyy = cv2.Sobel(blur, cv2.CV_32F, 0, 2, ksize=3)
    dxy = cv2.Sobel(blur, cv2.CV_32F, 1, 1, ksize=3)
    tr = dxx + dyy
    det = np.sqrt(np.maximum((dxx - dyy) ** 2 + 4 * dxy ** 2, 0.0))
    l1 = 0.5 * (tr + det)
    l2 = 0.5 * (tr - det)
    # Dark vessels on brighter mucosa -> positive dominant curvature
    vess = np.maximum(np.maximum(l1, l2), 0.0)
    return float(vess.mean()), float(np.percentile(vess, 95))


def extract_features(img_bgr: np.ndarray) -> dict[str, float]:
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    green = img_bgr[:, :, 1].astype(np.float32)

    gx = cv2.Sobel(green, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(green, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = np.arctan2(gy, gx)
    hist_ang, _ = np.histogram(ang, bins=18, range=(-np.pi, np.pi), weights=mag)
    hist_ang = hist_ang / max(hist_ang.sum(), 1e-6)
    ang_entropy = float(-np.sum(hist_ang * np.log(hist_ang + 1e-12)))

    f = np.abs(np.fft.fftshift(np.fft.fft2(green - green.mean())))
    h, w = green.shape
    yy, xx = np.ogrid[:h, :w]
    rr = np.hypot(yy - h / 2, xx - w / 2)
    hf_ratio = float(f[rr > 40].sum() / max(f.sum(), 1e-6))

    v2_mean, v2_p95 = frangi_proxy(green, 2.0)
    v4_mean, v4_p95 = frangi_proxy(green, 4.0)
    edges = cv2.Canny(gray, 50, 150)

    return {
        "mean_r": float(img_bgr[:, :, 2].mean()),
        "mean_g": float(img_bgr[:, :, 1].mean()),
        "mean_b": float(img_bgr[:, :, 0].mean()),
        "std_g": float(green.std()),
        "mean_hue": float(hsv[:, :, 0].mean()),
        "mean_sat": float(hsv[:, :, 1].mean()),
        "mean_val": float(hsv[:, :, 2].mean()),
        "mean_lab_a": float(lab[:, :, 1].mean()),
        "mean_lab_b": float(lab[:, :, 2].mean()),
        "laplacian_var": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
        "canny_density": float((edges > 0).mean()),
        "sobel_mag_mean": float(mag.mean()),
        "orient_entropy": ang_entropy,
        "fft_hf_ratio": hf_ratio,
        "vessel_s2_mean": v2_mean,
        "vessel_s2_p95": v2_p95,
        "vessel_s4_mean": v4_mean,
        "vessel_s4_p95": v4_p95,
    }


def best_1d_threshold_acc(vals: np.ndarray, y: np.ndarray) -> int:
    best = 0
    for thr in np.unique(vals):
        for sign in (1, -1):
            pred = (vals >= thr) if sign == 1 else (vals <= thr)
            acc = int((pred == y).sum())
            if acc > best:
                best = acc
    return best


def loo_1nn_acc(X: np.ndarray, y: np.ndarray) -> int:
    mu = X.mean(axis=0)
    sd = X.std(axis=0) + 1e-6
    Z = (X - mu) / sd
    hits = 0
    for i in range(len(y)):
        dists = np.linalg.norm(Z - Z[i], axis=1)
        dists[i] = np.inf
        if y[int(np.argmin(dists))] == y[i]:
            hits += 1
    return hits


def main():
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))["diagnoses"]
    keys = sorted(gt.keys())
    y = np.array([1 if gt[k] == "malignant" else 0 for k in keys], dtype=int)

    feats = []
    for k in keys:
        img = cv2.imread(str(CASE_DIR / k))
        assert img is not None, f"missing {k}"
        feats.append(extract_features(img))

    feat_names = list(feats[0].keys())
    X = np.array([[f[n] for n in feat_names] for f in feats], dtype=np.float64)

    results = {}
    for idx, name in enumerate(feat_names):
        acc = best_1d_threshold_acc(X[:, idx], y)
        rew = 1 if acc == len(keys) else 0
        results[name] = {"best_1d_matched": acc, "total": len(keys), "reward": rew}
        print(f"[1D {name:16s}] best_matched={acc:2d}/12 | reward={rew}")

    loo = loo_1nn_acc(X, y)
    loo_rew = 1 if loo == len(keys) else 0
    results["standardized_loo_1nn"] = {"matched": loo, "total": len(keys), "reward": loo_rew}
    print(f"[standardized_loo_1nn] matched={loo:2d}/12 | reward={loo_rew}")

    out_path = TASK_DIR / "authoring" / "anti_cv_results.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    assert all(v["reward"] == 0 for v in results.values()), "A classical feature/1-NN heuristic achieved 12/12!"
    print("ALL CLASSICAL CV HEURISTICS & LOO 1-NN FAILED (reward = 0).")


if __name__ == "__main__":
    main()
