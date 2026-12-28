#!/usr/bin/env python3
import argparse
import json
import math
from pathlib import Path

VALID_EXP = {1, 2, 3, 4}
VALID_CELL_GRADE = {"A", "B", "C", "ND"}
REQUIRED_FIELDS = {"expansion", "icm", "te"}


class StrictJSONError(ValueError):
    pass


def strict_object_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    seen_norm: set[str] = set()
    for raw_k, val in pairs:
        if not isinstance(raw_k, str):
            raise StrictJSONError("non-string JSON key")
        norm_k = raw_k.strip()
        if raw_k in out or norm_k in seen_norm:
            raise StrictJSONError(f"duplicate or whitespace-colliding key: {raw_k!r}")
        seen_norm.add(norm_k)
        out[raw_k] = val
    return out


def reject_nonfinite_constant(token: str) -> None:
    raise StrictJSONError(f"non-finite JSON constant not allowed: {token!r}")


def reject_nonfinite_float(token: str) -> float:
    val = float(token)
    if not math.isfinite(val):
        raise StrictJSONError(f"non-finite JSON float not allowed: {token!r}")
    return val


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    reward_path = Path(args.reward)
    report_path = Path(args.report)

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_map: dict[str, dict[str, object]] = gt_data["predictions"]
    expected_keys = set(gt_map.keys())

    pred_path = Path(args.pred)
    if not pred_path.is_file():
        write_outputs(reward_path, report_path, 0, {"status": "missing_answer", "reward": 0.0})
        return

    try:
        raw_text = pred_path.read_text(encoding="utf-8")
        if not raw_text.strip():
            write_outputs(reward_path, report_path, 0, {"status": "empty_answer", "reward": 0.0})
            return
        parsed = json.loads(
            raw_text,
            object_pairs_hook=strict_object_pairs_hook,
            parse_constant=reject_nonfinite_constant,
            parse_float=reject_nonfinite_float,
        )
    except Exception as exc:
        write_outputs(
            reward_path,
            report_path,
            0,
            {"status": "invalid_json", "error": str(exc), "reward": 0.0},
        )
        return

    if not isinstance(parsed, dict) or set(parsed.keys()) != {"predictions"}:
        write_outputs(reward_path, report_path, 0, {"status": "invalid_top_level", "reward": 0.0})
        return

    pred_map = parsed.get("predictions")
    if not isinstance(pred_map, dict):
        write_outputs(reward_path, report_path, 0, {"status": "invalid_predictions_type", "reward": 0.0})
        return

    if any(k != k.strip() for k in pred_map.keys()):
        write_outputs(reward_path, report_path, 0, {"status": "whitespace_key", "reward": 0.0})
        return

    submitted_keys = set(pred_map.keys())
    if submitted_keys != expected_keys:
        write_outputs(
            reward_path,
            report_path,
            0,
            {
                "status": "key_set_mismatch",
                "missing_keys": sorted(expected_keys - submitted_keys),
                "extra_keys": sorted(submitted_keys - expected_keys),
                "reward": 0.0,
            },
        )
        return

    exact_embryos = 0
    exp_correct = 0
    icm_correct = 0
    te_correct = 0
    invalid_entries: list[str] = []
    per_case: dict[str, dict[str, object]] = {}

    for k in sorted(expected_keys):
        gt_e = gt_map[k]
        p_e = pred_map[k]
        if not isinstance(p_e, dict) or any(fk != fk.strip() for fk in p_e.keys()) or set(p_e.keys()) != REQUIRED_FIELDS:
            invalid_entries.append(k)
            per_case[k] = {"gt": gt_e, "pred": p_e, "exact": False, "error": "invalid_entry_schema"}
            continue

        p_exp = p_e["expansion"]
        p_icm = p_e["icm"]
        p_te = p_e["te"]

        valid_exp = isinstance(p_exp, int) and not isinstance(p_exp, bool) and p_exp in VALID_EXP
        valid_icm = isinstance(p_icm, str) and p_icm in VALID_CELL_GRADE
        valid_te = isinstance(p_te, str) and p_te in VALID_CELL_GRADE
        if not (valid_exp and valid_icm and valid_te):
            invalid_entries.append(k)
            per_case[k] = {"gt": gt_e, "pred": p_e, "exact": False, "error": "invalid_field_value"}
            continue

        ok_exp = p_exp == gt_e["expansion"]
        ok_icm = p_icm == gt_e["icm"]
        ok_te = p_te == gt_e["te"]
        ok_all = ok_exp and ok_icm and ok_te
        if ok_exp:
            exp_correct += 1
        if ok_icm:
            icm_correct += 1
        if ok_te:
            te_correct += 1
        if ok_all:
            exact_embryos += 1
        per_case[k] = {
            "gt": gt_e,
            "pred": p_e,
            "exact": ok_all,
            "ok_exp": ok_exp,
            "ok_icm": ok_icm,
            "ok_te": ok_te,
        }

    total = len(expected_keys)
    passed = (exact_embryos == total) and (len(invalid_entries) == 0)
    reward = 1 if passed else 0

    write_outputs(
        reward_path,
        report_path,
        reward,
        {
            "status": "ok",
            "reward": float(reward),
            "passed": passed,
            "exact_embryos": exact_embryos,
            "total": total,
            "exp_correct": exp_correct,
            "icm_correct": icm_correct,
            "te_correct": te_correct,
            "components_correct": exp_correct + icm_correct + te_correct,
            "components_total": total * 3,
            "invalid_entries": invalid_entries,
            "per_case": per_case,
        },
    )


if __name__ == "__main__":
    main()
