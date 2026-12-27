"""Manifest and verification helper for licensed public ML datasets.

This script does NOT invent or silently download gated datasets.
It prints official sources, licenses, target placement paths under raw/,
and computes SHA-256 checksums for any raw files the engineer has downloaded.
"""
import hashlib
import json
from pathlib import Path
from typing import Dict, List

DATA_ROOT = Path(__file__).resolve().parent
RAW_DIR = DATA_ROOT / "raw"

SOURCES: List[Dict[str, str]] = [
    {
        "id": "uci_student_performance",
        "kind": "tabular",
        "url": "https://archive.ics.uci.edu/dataset/320/student+performance",
        "license": "CC BY 4.0",
        "expected_file": "raw/uci_student_performance.csv",
        "notes": "Drop G3 when predicting mid-term checkpoint; keep only prior/observed features.",
    },
    {
        "id": "oulad",
        "kind": "tabular",
        "url": "https://analyse.kmi.open.ac.uk/open_dataset",
        "license": "CC BY 4.0",
        "expected_file": "raw/oulad_merged.csv",
        "notes": "Recommended for temporal & student-grouped train/val/test splits.",
    },
    {
        "id": "openstax_textbooks",
        "kind": "text",
        "url": "https://openstax.org/subjects",
        "license": "CC BY 4.0",
        "expected_file": "raw/openstax_corpus.jsonl",
        "notes": "CS, Mathematics, and College Success / Study Skills chapters.",
    },
    {
        "id": "sciq",
        "kind": "text",
        "url": "https://allenai.org/data/sciq",
        "license": "CC BY-NC 3.0",
        "expected_file": "raw/sciq_qa.jsonl",
        "notes": "Non-commercial license — verify before any commercial deployment.",
    },
    {
        "id": "wikipedia_academic",
        "kind": "text",
        "url": "https://dumps.wikimedia.org/",
        "license": "CC BY-SA 4.0",
        "expected_file": "raw/wikipedia_academic.jsonl",
        "notes": "Filter to CS, Programming, Math, and Study Skills categories.",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_raw_sources() -> Dict:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    status = []
    present_count = 0
    for src in SOURCES:
        fp = DATA_ROOT / src["expected_file"]
        exists = fp.is_file()
        if exists:
            present_count += 1
        status.append(
            {
                "id": src["id"],
                "kind": src["kind"],
                "license": src["license"],
                "url": src["url"],
                "expected_file": src["expected_file"],
                "downloaded": exists,
                "size_bytes": fp.stat().st_size if exists else 0,
                "sha256": sha256_file(fp) if exists else None,
            }
        )
    return {
        "raw_dir": str(RAW_DIR),
        "downloaded_sources": present_count,
        "total_catalog_sources": len(SOURCES),
        "sources": status,
    }


if __name__ == "__main__":
    print(json.dumps(inspect_raw_sources(), indent=2))
