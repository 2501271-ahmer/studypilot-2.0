"""Deterministic cleaning, PII-redaction, deduplication, and leakage-free splitting
pipeline for StudyPilot 2.0 tabular and academic language datasets.

Uses pure Python stdlib so it runs in any environment without heavy ML dependencies.
"""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

# Columns that represent future outcomes and must NEVER be kept as input features
FORBIDDEN_FUTURE_COLUMNS: Set[str] = {
    "final_exam_score",
    "final_grade",
    "next_term_gpa",
    "post_term_dropout_reason",
    "certificate_issued",
    "g3",
}

# PII patterns redacted from academic text
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]?\d{4}(?!\d)")
STUDENT_ID_RE = re.compile(r"\b(?:STU|REG|ROLL)[-_ ]?\d{4,10}\b", re.IGNORECASE)
URL_TOKEN_RE = re.compile(r"(https?://\S+?[?&](?:token|key|secret|sig|auth)=)[^&\s]+", re.IGNORECASE)
CTRL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
WHITESPACE_RE = re.compile(r"[ \t]+")
MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
ALLOWED_DOMAINS = {"cs", "programming", "math", "study_skills", "academic", "qa"}


def normalize_text(raw: str) -> str:
    txt = unicodedata.normalize("NFKC", raw or "")
    txt = txt.replace("\r\n", "\n").replace("\r", "\n")
    txt = CTRL_CHAR_RE.sub("", txt)
    txt = WHITESPACE_RE.sub(" ", txt)
    txt = MULTI_NEWLINE_RE.sub("\n\n", txt)
    return txt.strip()


def redact_pii(text: str) -> str:
    txt = EMAIL_RE.sub("[EMAIL]", text)
    txt = STUDENT_ID_RE.sub("[STUDENT_ID]", txt)
    txt = URL_TOKEN_RE.sub(r"\1[REDACTED]", txt)
    txt = PHONE_RE.sub("[PHONE]", txt)
    return txt


def is_corrupted_text(text: str, min_chars: int = 30) -> bool:
    if len(text) < min_chars:
        return True
    if "\ufffd" in text:  # Unicode replacement char
        return True
    alpha_count = sum(1 for ch in text if ch.isalpha())
    if alpha_count / max(1, len(text)) < 0.40:
        return True
    return False


def stable_hash_key(value: str, seed: str = "studypilot-v2") -> str:
    return hashlib.sha256(f"{seed}:{value}".encode("utf-8")).hexdigest()


def assign_split(hash_hex: str, train_ratio: float = 0.70, val_ratio: float = 0.15) -> str:
    bucket = int(hash_hex[:8], 16) / float(0xFFFFFFFF)
    if bucket < train_ratio:
        return "train"
    if bucket < train_ratio + val_ratio:
        return "val"
    return "test"


def clean_tabular_records(
    rows: List[Dict[str, str]],
    target_col: str,
    group_col: Optional[str] = None,
    time_col: Optional[str] = None,
    seed: str = "studypilot-v2",
) -> Tuple[Dict[str, List[Dict[str, str]]], Dict]:
    """
    Deduplicate tabular rows, strip forbidden future-leakage columns (except target),
    and split reproducibly using group_col (no student crosses splits) and/or
    time_col (latest period goes to test when available).
    """
    if not rows:
        return {"train": [], "val": [], "test": []}, {"input_rows": 0, "kept_rows": 0, "duplicates_removed": 0, "dropped_columns": []}

    sample_cols = list(rows[0].keys())
    dropped_cols = [
        c for c in sample_cols if c.lower() in FORBIDDEN_FUTURE_COLUMNS and c != target_col
    ]
    kept_cols = [c for c in sample_cols if c not in dropped_cols]

    seen: Set[str] = set()
    cleaned: List[Dict[str, str]] = []
    duplicates = 0
    missing_target = 0

    for row in rows:
        tgt = (row.get(target_col) or "").strip()
        if tgt == "":
            missing_target += 1
            continue
        proj = {c: (row.get(c) or "").strip() for c in kept_cols}
        sig = hashlib.sha256(json.dumps(proj, sort_keys=True).encode("utf-8")).hexdigest()
        if sig in seen:
            duplicates += 1
            continue
        seen.add(sig)
        cleaned.append(proj)

    splits: Dict[str, List[Dict[str, str]]] = {"train": [], "val": [], "test": []}

    # Group-aware split prevents student/entity leakage across splits.
    # If time_col is present and has >= 3 distinct periods, use chronological split.
    time_values = sorted({r[time_col] for r in cleaned if time_col and r.get(time_col, "") != ""}) if time_col else []
    use_temporal = False
    if time_col and len(time_values) >= 3:
        try:
            time_values = sorted(time_values, key=lambda v: float(v))
            use_temporal = True
        except ValueError:
            use_temporal = False

    if use_temporal and time_col:
        test_period = time_values[-1]
        val_period = time_values[-2]
        for r in cleaned:
            tv = r.get(time_col, "")
            if tv == test_period:
                splits["test"].append(r)
            elif tv == val_period:
                splits["val"].append(r)
            else:
                splits["train"].append(r)
    else:
        for r in cleaned:
            key = r[group_col] if (group_col and r.get(group_col)) else json.dumps(r, sort_keys=True)
            sp = assign_split(stable_hash_key(key, seed=seed))
            splits[sp].append(r)

    stats = {
        "input_rows": len(rows),
        "kept_rows": len(cleaned),
        "duplicates_removed": duplicates,
        "missing_target_dropped": missing_target,
        "dropped_columns": dropped_cols,
        "split_mode": "temporal" if use_temporal else ("grouped_hash" if group_col else "row_hash"),
        "split_sizes": {k: len(v) for k, v in splits.items()},
    }
    return splits, stats


def clean_text_records(
    records: Iterable[Dict],
    min_chars: int = 30,
    seed: str = "studypilot-v2",
) -> Tuple[Dict[str, List[Dict]], Dict]:
    """
    Normalize text, redact PII, filter corrupted/too-short documents,
    deduplicate on normalized lowercase hash, and split deterministically.
    """
    seen_hashes: Set[str] = set()
    splits: Dict[str, List[Dict]] = {"train": [], "val": [], "test": []}
    total = 0
    kept = 0
    dups = 0
    corrupted = 0
    pii_redacted_docs = 0

    for rec in records:
        total += 1
        raw_text = str(rec.get("text") or "")
        norm = normalize_text(raw_text)
        redacted = redact_pii(norm)
        if redacted != norm:
            pii_redacted_docs += 1
        if is_corrupted_text(redacted, min_chars=min_chars):
            corrupted += 1
            continue
        doc_hash = stable_hash_key(redacted.lower(), seed="dedup")
        if doc_hash in seen_hashes:
            dups += 1
            continue
        seen_hashes.add(doc_hash)

        domain = str(rec.get("domain") or "academic").strip().lower()
        if domain not in ALLOWED_DOMAINS:
            domain = "academic"
        clean_doc = {
            "id": str(rec.get("id") or doc_hash[:12]),
            "source": str(rec.get("source") or "unknown").strip(),
            "license": str(rec.get("license") or "unspecified").strip(),
            "domain": domain,
            "lang": str(rec.get("lang") or "en").strip().lower(),
            "text": redacted,
        }
        sp = assign_split(stable_hash_key(clean_doc["id"], seed=seed))
        splits[sp].append(clean_doc)
        kept += 1

    stats = {
        "input_docs": total,
        "kept_docs": kept,
        "duplicates_removed": dups,
        "corrupted_removed": corrupted,
        "pii_redacted_docs": pii_redacted_docs,
        "split_sizes": {k: len(v) for k, v in splits.items()},
    }
    return splits, stats


def write_tabular_splits(splits: Dict[str, List[Dict[str, str]]], out_dir: Path, stats: Dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        path = out_dir / f"{name}.csv"
        fieldnames = list(rows[0].keys()) if rows else []
        with path.open("w", newline="", encoding="utf-8") as f:
            if fieldnames:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader()
                w.writerows(rows)
    (out_dir / "clean_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")


def write_text_splits(splits: Dict[str, List[Dict]], out_dir: Path, stats: Dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, docs in splits.items():
        path = out_dir / f"{name}.jsonl"
        with path.open("w", encoding="utf-8") as f:
            for d in docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
    (out_dir / "clean_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description="StudyPilot 2.0 ML Dataset Cleaning Pipeline")
    sub = p.add_subparsers(dest="mode", required=True)

    pt = sub.add_parser("tabular")
    pt.add_argument("--input", required=True)
    pt.add_argument("--out", required=True)
    pt.add_argument("--target", required=True)
    pt.add_argument("--group-col", default="")
    pt.add_argument("--time-col", default="")

    px = sub.add_parser("text")
    px.add_argument("--input", required=True)
    px.add_argument("--out", required=True)
    px.add_argument("--min-chars", type=int, default=30)

    args = p.parse_args()
    if args.mode == "tabular":
        with Path(args.input).open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        splits, stats = clean_tabular_records(
            rows,
            target_col=args.target,
            group_col=args.group_col or None,
            time_col=args.time_col or None,
        )
        write_tabular_splits(splits, Path(args.out), stats)
        print(json.dumps(stats, indent=2))
    else:
        records = []
        with Path(args.input).open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        splits, stats = clean_text_records(records, min_chars=args.min_chars)
        write_text_splits(splits, Path(args.out), stats)
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
