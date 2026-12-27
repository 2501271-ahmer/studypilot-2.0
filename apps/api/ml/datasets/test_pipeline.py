"""Unit tests for StudyPilot 2.0 ML dataset cleaning & validation pipeline.

Uses tiny in-memory/temp fixtures strictly for testing pipeline logic.
These fixtures are NEVER used as training data.
"""
import sys
import tempfile
from pathlib import Path

DS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DS_DIR))

from clean_pipeline import (
    clean_tabular_records,
    clean_text_records,
    write_tabular_splits,
    write_text_splits,
)
from collect_sources import inspect_raw_sources
from validate_datasets import validate_tabular_splits, validate_text_splits


def run_tests():
    # 1. Source manifest reports honest download status (no fabricated downloads)
    inv = inspect_raw_sources()
    assert inv["total_catalog_sources"] >= 5
    assert inv["downloaded_sources"] == 0

    # 2. Tabular cleaning: removes duplicate rows, drops forbidden future cols, prevents group leakage
    rows = []
    for sid in range(1, 31):
        for term in (1, 2, 3):
            rows.append(
                {
                    "student_id": f"S{sid}",
                    "term_index": str(term),
                    "attendance_pct": str(70 + (sid % 25)),
                    "previous_gpa": str(round(2.0 + (sid % 15) * 0.1, 2)),
                    "G3": "99",  # forbidden future leakage column!
                    "target_final_score": str(60 + (sid % 35)),
                }
            )
    rows.append(dict(rows[0]))  # exact duplicate

    tab_splits, tab_stats = clean_tabular_records(
        rows, target_col="target_final_score", group_col="student_id", time_col="term_index"
    )
    assert tab_stats["duplicates_removed"] == 1
    assert "G3" in tab_stats["dropped_columns"]
    assert tab_stats["split_mode"] == "temporal"

    with tempfile.TemporaryDirectory() as tmp:
        out_tab = Path(tmp) / "tab"
        write_tabular_splits(tab_splits, out_tab, tab_stats)
        v_tab = validate_tabular_splits(out_tab, target_col="target_final_score")
        assert v_tab["ok"] is True, v_tab
        assert v_tab["duplicate_rows"] == 0
        assert v_tab["sufficient_for_training"] is False  # honest: 90 < 5000 rows

    # 3. Text cleaning: redacts PII, removes corrupted & duplicate docs, splits reproducibly
    docs = [
        {"id": "d1", "source": "openstax", "license": "CC BY 4.0", "domain": "cs", "lang": "en", "text": "AVL trees maintain balance using rotations in logarithmic time for fast ordered queries."},
        {"id": "d2", "source": "openstax", "license": "CC BY 4.0", "domain": "cs", "lang": "en", "text": "AVL trees maintain balance using rotations in logarithmic time for fast ordered queries."},  # dup
        {"id": "d3", "source": "notes", "license": "CC BY 4.0", "domain": "study_skills", "lang": "en", "text": "Contact alice@example.edu or STU-123456 or 555-234-5678 for peer tutoring study tips and plans."},
        {"id": "d4", "source": "bad", "license": "unspecified", "domain": "math", "lang": "en", "text": "too short"},
        {"id": "d5", "source": "bad", "license": "unspecified", "domain": "math", "lang": "en", "text": "corrupted \ufffd text " * 5},
    ]
    txt_splits, txt_stats = clean_text_records(docs, min_chars=30)
    assert txt_stats["duplicates_removed"] == 1
    assert txt_stats["corrupted_removed"] == 2
    assert txt_stats["pii_redacted_docs"] == 1
    assert txt_stats["kept_docs"] == 2

    with tempfile.TemporaryDirectory() as tmp:
        out_txt = Path(tmp) / "txt"
        write_text_splits(txt_splits, out_txt, txt_stats)
        v_txt = validate_text_splits(out_txt)
        assert v_txt["ok"] is True, v_txt
        assert v_txt["pii_hits"] == 0
        assert v_txt["cross_split_overlap"] == 0
        assert v_txt["sufficient_for_finetuning"] is False  # honest: < 50M tokens

    # 4. Deterministic reproducibility check
    txt_splits_2, _ = clean_text_records(docs, min_chars=30)
    assert {k: [d["id"] for d in v] for k, v in txt_splits.items()} == {
        k: [d["id"] for d in v] for k, v in txt_splits_2.items()
    }

    print("ALL ML DATASET PIPELINE TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
