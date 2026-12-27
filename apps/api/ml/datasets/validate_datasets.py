"""Data validation, leakage detection, PII scan, and quality statistics report
for StudyPilot 2.0 ML datasets (tabular & academic text corpus).
"""
import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set

from clean_pipeline import EMAIL_RE, FORBIDDEN_FUTURE_COLUMNS, STUDENT_ID_RE


def _numeric_stats(values: List[float]) -> Dict[str, float]:
    if not values:
        return {}
    return {
        "count": len(values),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "mean": round(statistics.fmean(values), 4),
        "median": round(statistics.median(values), 4),
    }


def validate_tabular_splits(
    data_dir: Path,
    target_col: str,
    group_col: Optional[str] = None,
) -> Dict:
    splits: Dict[str, List[Dict[str, str]]] = {}
    for name in ("train", "val", "test"):
        fp = data_dir / f"{name}.csv"
        if not fp.is_file():
            splits[name] = []
            continue
        with fp.open("r", encoding="utf-8") as f:
            splits[name] = list(csv.DictReader(f))

    errors: List[str] = []
    all_rows = splits["train"] + splits["val"] + splits["test"]
    total_rows = len(all_rows)
    if total_rows == 0:
        return {"ok": False, "errors": ["No tabular rows found"], "sufficient_for_training": False}

    cols = list(all_rows[0].keys())
    leaked_cols = [c for c in cols if c.lower() in FORBIDDEN_FUTURE_COLUMNS and c != target_col]
    if leaked_cols:
        errors.append(f"Forbidden future columns present as inputs: {leaked_cols}")

    # Check group leakage across splits
    group_overlap = 0
    if group_col and group_col in cols:
        seen_sets: Dict[str, Set[str]] = {
            k: {r[group_col] for r in v if r.get(group_col)} for k, v in splits.items()
        }
        overlap_tv = seen_sets["train"] & seen_sets["val"]
        overlap_tt = seen_sets["train"] & seen_sets["test"]
        overlap_vt = seen_sets["val"] & seen_sets["test"]
        group_overlap = len(overlap_tv | overlap_tt | overlap_vt)
        if group_overlap > 0:
            errors.append(f"Entity leakage detected across splits: {group_overlap} overlapping {group_col} value(s)")

    # Missing values & numeric feature distributions
    missing_counts: Dict[str, int] = {}
    feature_stats: Dict[str, Dict] = {}
    for c in cols:
        miss = sum(1 for r in all_rows if (r.get(c) or "").strip() == "")
        if miss > 0:
            missing_counts[c] = miss
        nums = []
        for r in all_rows:
            v = (r.get(c) or "").strip()
            if v == "":
                continue
            try:
                nums.append(float(v))
            except ValueError:
                nums = []
                break
        if nums:
            feature_stats[c] = _numeric_stats(nums)

    class_dist = dict(Counter(r.get(target_col, "") for r in all_rows)) if len({r.get(target_col, "") for r in all_rows}) <= 20 else {}

    # Exact row duplicate check
    sigs = [json.dumps(r, sort_keys=True) for r in all_rows]
    dup_count = len(sigs) - len(set(sigs))
    if dup_count > 0:
        errors.append(f"Duplicate rows found across dataset: {dup_count}")

    sufficient = total_rows >= 5000 and not errors
    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "total_rows": total_rows,
        "split_sizes": {k: len(v) for k, v in splits.items()},
        "group_overlap": group_overlap,
        "duplicate_rows": dup_count,
        "missing_values": missing_counts,
        "class_distribution": class_dist,
        "feature_stats": feature_stats,
        "sufficient_for_training": sufficient,
    }


def validate_text_splits(data_dir: Path) -> Dict:
    splits: Dict[str, List[Dict]] = {}
    for name in ("train", "val", "test"):
        fp = data_dir / f"{name}.jsonl"
        docs: List[Dict] = []
        if fp.is_file():
            with fp.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        docs.append(json.loads(line))
        splits[name] = docs

    errors: List[str] = []
    all_docs = splits["train"] + splits["val"] + splits["test"]
    if not all_docs:
        return {"ok": False, "errors": ["No text documents found"], "sufficient_for_training": False}

    # Text overlap leakage across splits
    text_sets = {k: {d.get("text", "").lower() for d in v} for k, v in splits.items()}
    overlap = (
        len(text_sets["train"] & text_sets["val"])
        + len(text_sets["train"] & text_sets["test"])
        + len(text_sets["val"] & text_sets["test"])
    )
    if overlap > 0:
        errors.append(f"Cross-split duplicate text leakage detected: {overlap} doc(s)")

    pii_hits = 0
    lengths: List[float] = []
    approx_tokens = 0
    domain_dist = Counter()
    lang_dist = Counter()
    license_dist = Counter()
    for d in all_docs:
        txt = str(d.get("text") or "")
        lengths.append(float(len(txt)))
        approx_tokens += len(txt.split())
        if EMAIL_RE.search(txt) or STUDENT_ID_RE.search(txt):
            pii_hits += 1
        domain_dist[str(d.get("domain") or "unknown")] += 1
        lang_dist[str(d.get("lang") or "unknown")] += 1
        license_dist[str(d.get("license") or "unspecified")] += 1

    if pii_hits > 0:
        errors.append(f"Potential unredacted PII detected in {pii_hits} doc(s)")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "total_docs": len(all_docs),
        "approx_tokens": approx_tokens,
        "split_sizes": {k: len(v) for k, v in splits.items()},
        "cross_split_overlap": overlap,
        "pii_hits": pii_hits,
        "text_length_chars": _numeric_stats(lengths),
        "domain_distribution": dict(domain_dist),
        "language_distribution": dict(lang_dist),
        "license_distribution": dict(license_dist),
        "sufficient_for_finetuning": approx_tokens >= 50_000_000 and not errors,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="StudyPilot 2.0 ML Dataset Validator")
    sub = p.add_subparsers(dest="mode", required=True)

    pt = sub.add_parser("tabular")
    pt.add_argument("--dir", required=True)
    pt.add_argument("--target", required=True)
    pt.add_argument("--group-col", default="")

    px = sub.add_parser("text")
    px.add_argument("--dir", required=True)

    args = p.parse_args()
    if args.mode == "tabular":
        res = validate_tabular_splits(Path(args.dir), target_col=args.target, group_col=args.group_col or None)
    else:
        res = validate_text_splits(Path(args.dir))
    print(json.dumps(res, indent=2))
    if not res.get("ok"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
