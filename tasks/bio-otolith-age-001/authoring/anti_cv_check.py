#!/usr/bin/env python3
"""K1 Classical CV Kill Check for packaged bio-otolith-age-001."""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.signal import find_peaks

TASK_ROOT = Path(__file__).resolve().parent.parent
GT_PATH = TASK_ROOT / "tests" / "gt.json"
ASSETS_DIR = TASK_ROOT / "environment" / "assets"
EVAL_PY = TASK_ROOT / "tests" / "evaluate.py"
OUT_JSON = TASK_ROOT / "authoring" / "cv_check_results.json"


def segment_otolith(im):
    _, mask = cv2.threshold(im[:, :, 2], 55, 255, cv2.THRESH_BINARY)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    n, lbl, st, cents = cv2.connectedComponentsWithStats(mask)
    c = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    return (lbl == c).astype(np.uint8), cents[c]


def extract_features(im):
    omask, (cx, cy) = segment_otolith(im)
    area = float(omask.sum())
    cnts, _ = cv2.findContours(omask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(cnts, key=cv2.contourArea)
    perim = float(cv2.arcLength(cnt, True))
    hull_area = float(cv2.contourArea(cv2.convexHull(cnt)))
    (_, _), (rw, rh), _ = cv2.minAreaRect(cnt)
    maj, min_ax = max(rw, rh), min(rw, rh)
    geom = np.array([area, perim, maj, min_ax, maj / max(min_ax, 1.0), area / max(hull_area, 1.0)])

    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    vals = gray[omask > 0].astype(np.float64)
    hist, _ = np.histogram(vals, bins=12, range=(0, 256), density=True)
    qs = np.percentile(vals, [5, 25, 50, 75, 95])
    inten = np.concatenate([[vals.mean(), vals.std()], qs, hist])

    H, W = gray.shape
    peak_counts, fft_vecs = [], []
    for ang_deg in range(0, 360, 15):
        rad = np.deg2rad(ang_deg)
        dx, dy = np.cos(rad), np.sin(rad)
        prof = []
        for r in range(1, 550):
            x, y = int(round(cx + r * dx)), int(round(cy + r * dy))
            if not (0 <= x < W and 0 <= y < H) or omask[y, x] == 0:
                break
            prof.append(float(gray[y, x]))
        if len(prof) < 60:
            continue
        arr = np.array(prof, dtype=np.float64)
        sm = np.convolve(arr, np.ones(7) / 7.0, mode="valid")
        pks, _ = find_peaks(-sm, distance=8, prominence=2.5)
        peak_counts.append(len(pks))
        rs = np.interp(np.linspace(0, len(arr) - 1, 128), np.arange(len(arr)), arr)
        rs -= rs.mean()
        fft_vecs.append(np.log1p(np.abs(np.fft.rfft(rs))[:32]))
    radial_peaks = np.array([
        np.median(peak_counts) if peak_counts else 0.0,
        np.percentile(peak_counts, 75) if peak_counts else 0.0,
        np.max(peak_counts) if peak_counts else 0.0,
    ])
    radial_fft = np.mean(fft_vecs, axis=0) if fft_vecs else np.zeros(32)

    imf = gray.astype(np.float32) / 255.0
    g_out = []
    for lam in [6.0, 12.0, 24.0]:
        for th in [0.0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]:
            kern = cv2.getGaborKernel((21, 21), lam * 0.56, th, lam, 0.5, 0)
            resp = cv2.filter2D(imf, cv2.CV_32F, kern)[omask > 0]
            g_out.extend([float(np.mean(np.abs(resp))), float(np.std(resp))])
    lap = cv2.Laplacian(gray, cv2.CV_32F)[omask > 0]
    c1 = float(np.mean(cv2.Canny(gray, 40, 120)[omask > 0] > 0))
    c2 = float(np.mean(cv2.Canny(gray, 80, 180)[omask > 0] > 0))
    gabor_edge = np.array(g_out + [float(np.abs(lap).mean()), float(lap.var()), c1, c2])
    return {"geom": geom, "inten": inten, "radial_peaks": radial_peaks, "radial_fft": radial_fft, "gabor_edge": gabor_edge}


def loo_ridge(X, y, alpha=5.0):
    N = len(y)
    preds = []
    for i in range(N):
        mask = np.arange(N) != i
        Xtr, ytr = X[mask], y[mask]
        mu, sd = Xtr.mean(axis=0), Xtr.std(axis=0) + 1e-8
        Ztr = np.hstack([(Xtr - mu) / sd, np.ones((len(ytr), 1))])
        zte = np.append((X[i] - mu) / sd, 1.0)
        reg = alpha * np.eye(Ztr.shape[1])
        reg[-1, -1] = 0.0
        w = np.linalg.solve(Ztr.T @ Ztr + reg, Ztr.T @ ytr)
        preds.append(int(np.clip(round(float(zte @ w)), 1, 30)))
    return preds


def loo_1nn(X, y):
    N = len(y)
    preds = []
    for i in range(N):
        mask = np.arange(N) != i
        Xtr, ytr = X[mask], y[mask]
        mu, sd = Xtr.mean(axis=0), Xtr.std(axis=0) + 1e-8
        d = np.linalg.norm((Xtr - mu) / sd - ((X[i] - mu) / sd)[None, :], axis=1)
        preds.append(int(ytr[int(np.argmin(d))]))
    return preds


def grade(sids, preds, tag):
    doc = {"ages": {s: int(p) for s, p in zip(sids, preds)}}
    pp, rp, rep = Path(f"/tmp/cv_oto_{tag}.json"), Path(f"/tmp/cv_oto_{tag}_r.txt"), Path(f"/tmp/cv_oto_{tag}_rep.json")
    pp.write_text(json.dumps(doc), encoding="utf-8")
    subprocess.run([sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(pp), "--reward", str(rp), "--report", str(rep)], check=True, capture_output=True)
    out = json.loads(rep.read_text(encoding="utf-8"))
    for p in [pp, rp, rep]:
        p.unlink(missing_ok=True)
    return out


def main():
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    sids = sorted(gt["ages"].keys())
    y = np.array([gt["ages"][s] for s in sids], dtype=np.float64)
    feats = [extract_features(cv2.imread(str(ASSETS_DIR / f"{s}.jpg"))) for s in sids]
    fdict = {k: np.array([f[k] for f in feats]) for k in feats[0]}
    fdict["combined_all"] = np.hstack(list(fdict.values()))

    results = {}
    for col, nm in [(0, "raw_radial_peaks_med"), (1, "raw_radial_peaks_p75"), (2, "raw_radial_peaks_max")]:
        preds = [int(np.clip(round(v), 1, 30)) for v in fdict["radial_peaks"][:, col]]
        rep = grade(sids, preds, nm)
        results[nm] = {"reward": rep["reward"], "within_1yr": f"{rep['within_tol']}/{rep['total']}", "exact": f"{rep['exact_matches']}/{rep['total']}", "mae": rep["mae_years"], "tau": rep["kendall_tau_strict_pairs"]}

    for fname, X in fdict.items():
        for mode, fn in [("loo_ridge", lambda M: loo_ridge(M, y, alpha=5.0)), ("loo_1nn", lambda M: loo_1nn(M, y))]:
            rep = grade(sids, fn(X), f"{fname}__{mode}")
            results[f"{fname}__{mode}"] = {"reward": rep["reward"], "within_1yr": f"{rep['within_tol']}/{rep['total']}", "exact": f"{rep['exact_matches']}/{rep['total']}", "mae": rep["mae_years"], "tau": rep["kendall_tau_strict_pairs"]}

    med_age = int(round(float(np.median(y))))
    rep_c = grade(sids, [med_age] * len(sids), "const_median")
    results["const_median"] = {"reward": rep_c["reward"], "within_1yr": f"{rep_c['within_tol']}/{rep_c['total']}", "exact": f"{rep_c['exact_matches']}/{rep_c['total']}", "mae": rep_c["mae_years"], "tau": rep_c["kendall_tau_strict_pairs"]}

    best_k = min(results, key=lambda k: (1 - results[k]["reward"], results[k]["mae"]))
    OUT_JSON.write_text(json.dumps({"best": {best_k: results[best_k]}, "all": results}, indent=2, ensure_ascii=True, allow_nan=False) + "\n", encoding="utf-8")
    print(f"All {len(results)} classical CV checks finished; max reward={max(v['reward'] for v in results.values())}; best={best_k} -> {results[best_k]}")


if __name__ == "__main__":
    main()
