#!/usr/bin/env python3
"""Deterministic binary verifier for bio-otolith-age-001.

Grading contract:
- Writes strict binary {0, 1} to --reward (reward.txt) and diagnostic JSON to --report.
- Pass criterion (exact integer arithmetic):
    (1) abs(pred_age - gt_age) <= 1 for every specimen O01..O12, AND
    (2) sum_abs_err * 4 <= 3 * total (inclusive MAE <= 0.75 years; for 12 specimens, sum_abs_err <= 9).
- Hardened against malformed JSON, NaN/Infinity constants, overflowing floats (e.g. 1e1000),
  duplicate or whitespace-colliding keys, invalid UTF-8 / unpaired surrogates, non-integer or
  boolean/float/string age values, and extra keys.
- Always exits 0 with reward 0 on malformed or missing candidate predictions.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def _contains_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def _reject_surrogates(obj):
    if isinstance(obj, str):
        if _contains_surrogate(obj):
            raise ValueError("unpaired UTF-16 surrogate in JSON string")
    elif isinstance(obj, list):
        for item in obj:
            _reject_surrogates(item)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _reject_surrogates(k)
            _reject_surrogates(v)


def strict_pairs(pairs):
    out = {}
    seen = set()
    for k, v in pairs:
        if not isinstance(k, str) or not k.strip():
            raise ValueError(f"invalid key: {k!r}")
        if _contains_surrogate(k):
            raise ValueError("unpaired UTF-16 surrogate in key")
        nk = k.strip()
        if k in out or nk in seen:
            raise ValueError(f"duplicate or whitespace-colliding key: {k!r}")
        seen.add(nk)
        out[k] = v
    return out


def strict_float(tok: str) -> float:
    val = float(tok)
    if not math.isfinite(val):
        raise ValueError(f"non-finite float token: {tok!r}")
    return val


def reject_const(tok: str):
    raise ValueError(f"non-finite JSON constant: {tok!r}")


def strict_json_loads(raw: str):
    if _contains_surrogate(raw):
        raise ValueError("unpaired UTF-16 surrogate in input")
    data = json.loads(
        raw,
        object_pairs_hook=strict_pairs,
        parse_float=strict_float,
        parse_constant=reject_const,
    )
    _reject_surrogates(data)
    return data


def kendall_tau_strict(gt_vals: list[int], pr_vals: list[int]) -> float:
    n = len(gt_vals)
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            dg = gt_vals[i] - gt_vals[j]
            dp = pr_vals[i] - pr_vals[j]
            if dg == 0 or dp == 0:
                continue
            if (dg > 0) == (dp > 0):
                conc += 1
            else:
                disc += 1
    denom = conc + disc
    return round((conc - disc) / denom, 4) if denom else 0.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt_doc = strict_json_loads(args.gt.read_text(encoding="utf-8", errors="strict"))
    gt_ages = {k: int(v) for k, v in gt_doc["ages"].items()}
    tol = int(gt_doc.get("tolerance_years", 1))
    # Exact rational threshold: MAE <= 3/4 = 0.75 years
    mae_num = int(gt_doc.get("max_mae_numerator", 3))
    mae_den = int(gt_doc.get("max_mae_denominator", 4))
    expected_ids = set(gt_ages.keys())
    total = len(expected_ids)

    def finish(reward: int, report: dict) -> int:
        args.reward.parent.mkdir(parents=True, exist_ok=True)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.reward.write_text(f"{int(reward)}\n", encoding="utf-8")
        payload = json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
        args.report.write_text(payload, encoding="utf-8")
        print(payload, end="")
        return 0

    if not args.pred.is_file():
        return finish(0, {"status": "missing_answer", "reward": 0})

    try:
        raw_bytes = args.pred.read_bytes()
        raw = raw_bytes.decode("utf-8", errors="strict")
        if not raw.strip():
            return finish(0, {"status": "empty_answer", "reward": 0})
        data = strict_json_loads(raw)
    except Exception as exc:
        return finish(0, {"status": "invalid_json", "error": str(exc), "reward": 0})

    if not isinstance(data, dict) or any(k != k.strip() for k in data) or set(data.keys()) != {"ages"}:
        return finish(0, {"status": "invalid_schema", "reward": 0})

    pa = data["ages"]
    if not isinstance(pa, dict) or any(k != k.strip() for k in pa) or set(pa.keys()) != expected_ids:
        return finish(0, {"status": "key_mismatch", "reward": 0})

    pred_ages: dict[str, int] = {}
    for sid in sorted(expected_ids):
        v = pa[sid]
        # Strict positive integer check: reject bool, float (even 7.0), str, None, huge ints
        if isinstance(v, bool) or not isinstance(v, int):
            return finish(0, {"status": "invalid_age_type", "specimen": sid, "reward": 0})
        if v < 1 or v > 40:
            return finish(0, {"status": "age_out_of_range", "specimen": sid, "reward": 0})
        pred_ages[sid] = v

    exact_cnt = 0
    within_tol_cnt = 0
    sum_abs_err = 0
    max_abs_err = 0
    per_spec = {}
    gt_vec: list[int] = []
    pr_vec: list[int] = []

    for sid in sorted(expected_ids):
        g = gt_ages[sid]
        p = pred_ages[sid]
        err = abs(p - g)
        sum_abs_err += err
        if err > max_abs_err:
            max_abs_err = err
        gt_vec.append(g)
        pr_vec.append(p)
        exact_cnt += int(err == 0)
        within_tol_cnt += int(err <= tol)
        per_spec[sid] = {
            "gt_age": g,
            "pred_age": p,
            "signed_err": p - g,
            "abs_err": err,
            "within_tol": err <= tol,
        }

    # Exact integer inequality for inclusive MAE <= mae_num / mae_den (3/4 = 0.75)
    mae_ok = (sum_abs_err * mae_den) <= (mae_num * total)
    passed = bool(within_tol_cnt == total and mae_ok)
    return finish(
        int(passed),
        {
            "status": "ok",
            "reward": int(passed),
            "exact_matches": exact_cnt,
            "within_tol": within_tol_cnt,
            "total": total,
            "tolerance_years": tol,
            "sum_abs_err": sum_abs_err,
            "max_sum_abs_err": (mae_num * total) // mae_den,
            "mae_years": round(sum_abs_err / total, 4),
            "max_mae_years": mae_num / mae_den,
            "max_abs_err": max_abs_err,
            "kendall_tau_strict_pairs": kendall_tau_strict(gt_vec, pr_vec),
            "per_specimen": per_spec,
        },
    )


if __name__ == "__main__":
    raise SystemExit(main())
