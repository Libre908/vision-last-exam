#!/usr/bin/env python3
"""Deterministic binary verifier for med-larynx-cenbi-001."""
import argparse
import json
import sys
from pathlib import Path

EXPECTED_CASES = [f"case_{i:02d}.png" for i in range(1, 13)]
EXPECTED_SET = set(EXPECTED_CASES)
VALID_LABELS = {"benign", "malignant"}


def reject_non_finite_constant(token: str):
    raise ValueError(f"non-standard JSON numeric constant not allowed: {token!r}")


def strict_unique_object_pairs(pairs):
    """Reject literal duplicate keys AND whitespace-folded key collisions."""
    result = {}
    seen_stripped = {}
    for key, value in pairs:
        if not isinstance(key, str):
            raise ValueError(f"non-string JSON key: {key!r}")
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        folded = key.strip()
        if folded in seen_stripped:
            raise ValueError(
                f"whitespace-colliding JSON keys: {seen_stripped[folded]!r} vs {key!r}"
            )
        seen_stripped[folded] = key
        result[key] = value
    return result


def normalize_case_key(raw_key: str) -> str:
    s = raw_key.strip()
    if s.startswith("/workspace/cases/"):
        s = s[len("/workspace/cases/"):]
    elif s.startswith("cases/"):
        s = s[len("cases/"):]
    return s


def normalize_label(raw_val) -> str:
    if not isinstance(raw_val, str):
        return ""
    return raw_val.strip().lower()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_diag = {k: normalize_label(gt_data["diagnoses"][k]) for k in EXPECTED_CASES}

    report = {
        "task": "vle/med-larynx-cenbi-001",
        "gt_diagnoses": gt_diag,
        "pred_diagnoses": None,
        "valid_format": False,
        "matched_count": 0,
        "total": len(EXPECTED_CASES),
        "raw_accuracy": 0.0,
        "exact_match": False,
        "continuous_score": 0.0,
        "passed": False,
        "reward": 0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            raw_text = args.pred.read_text(encoding="utf-8")
            if not raw_text.strip():
                raise ValueError("empty prediction file")
            pred_data = json.loads(
                raw_text,
                object_pairs_hook=strict_unique_object_pairs,
                parse_constant=reject_non_finite_constant,
            )
        except Exception as exc:
            pred_data = None
            report["error"] = f"invalid JSON: {exc}"

        if isinstance(pred_data, dict):
            extra_top = sorted(set(pred_data.keys()) - {"diagnoses"})
            if extra_top:
                report["error"] = f"unexpected top-level JSON keys: {extra_top}"
            elif not isinstance(pred_data.get("diagnoses"), dict):
                report["error"] = "JSON root must contain a 'diagnoses' object"
        elif report["error"] is None:
            report["error"] = "JSON root must be an object containing a 'diagnoses' object"

        if report["error"] is None and isinstance(pred_data, dict):
            raw_diag = pred_data["diagnoses"]
            norm_diag = {}
            key_collision = False
            for rk, rv in raw_diag.items():
                nk = normalize_case_key(rk)
                if nk in norm_diag:
                    key_collision = True
                    report["error"] = f"duplicate normalized case key: {nk!r}"
                    break
                norm_diag[nk] = normalize_label(rv)

            if not key_collision:
                extra_keys = sorted(set(norm_diag.keys()) - EXPECTED_SET)
                missing_keys = sorted(EXPECTED_SET - set(norm_diag.keys()))
                report["pred_diagnoses"] = norm_diag
                if extra_keys or missing_keys:
                    report["error"] = (
                        f"key mismatch: missing={missing_keys}, extra={extra_keys}"
                    )
                else:
                    invalid_vals = {
                        k: v for k, v in norm_diag.items() if v not in VALID_LABELS
                    }
                    if invalid_vals:
                        report["error"] = (
                            f"invalid labels (expected 'benign' or 'malignant'): {invalid_vals}"
                        )
                    else:
                        report["valid_format"] = True
                        matched = sum(
                            1 for k in EXPECTED_CASES if norm_diag[k] == gt_diag[k]
                        )
                        report["matched_count"] = matched
                        report["raw_accuracy"] = round(matched / len(EXPECTED_CASES), 6)
                        report["continuous_score"] = report["raw_accuracy"]
                        report["exact_match"] = matched == len(EXPECTED_CASES)

    # VLE_BINARY_PASS_GATE
    report["passed"] = bool(report["valid_format"] and report["exact_match"])
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(
        json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
