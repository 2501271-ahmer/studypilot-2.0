# StudyPilot 2.0 — Custom ML Dataset Documentation & License Inventory

> **Status:** Pipeline ready; **NO public datasets have been downloaded or bundled in this repository yet.**
> Do not claim a model is trained or evaluated until real licensed raw files are placed in `raw/`, cleaned via `clean_pipeline.py`, and validated via `validate_datasets.py`.

---

## 1. Models Supported & Target Schemas

### A. Academic Performance Prediction (Regression)
* **Task:** Predict end-of-term GPA (`0.0 – 4.0`) or final course percentage (`0 – 100`) **using only information observable before the prediction checkpoint** (e.g., mid-semester).
* **Allowed Input Features (`tabular_performance`):**
  * `attendance_pct` (`0.0 – 100.0`, nullable — missing is **not** imputed as `0`)
  * `previous_gpa` (`0.0 – 4.0`, strictly prior term)
  * `prior_grade_avg` (`0.0 – 100.0`, strictly prior assessments)
  * `assignment_completion_pct` (`0.0 – 100.0`, observed to date)
  * `missed_deadlines` (int `>= 0`, observed to date)
  * `quiz_avg_pct` (`0.0 – 100.0`, observed to date)
  * `midterm_or_test_avg_pct` (`0.0 – 100.0`, observed to date)
  * `study_hours_per_week` (float `>= 0`, optional / self-reported or tracked)
  * `course_workload_hours` (float `>= 0`, credit hours / expected weekly hours)
  * `term_index` (int `>= 1`, used for **temporal splitting**)
* **Target Variable:** `target_final_score` (`0.0 – 100.0`) or `target_next_gpa` (`0.0 – 4.0`).
* **Forbidden Leakage Columns (must NEVER appear as inputs):** `final_exam_score`, `final_grade`, `next_term_gpa`, `post_term_dropout_reason`, `certificate_issued`, `G3` (when predicting earlier checkpoint), `target_*`.

### B. Academic Risk Classification (Advisory Support Indicator)
* **Task:** Estimate advisory support class (`on_track`, `check_in_suggested`, `support_recommended`) using the **same pre-checkpoint features** above.
* **Target Variable:** `target_risk_label` (`0` = on_track, `1` = check_in_suggested, `2` = support_recommended).
* **Policy:** Outputs are **advisory only** for educators/students; never used for automated punishment or suspension.

### C. StudyPilot Academic Language Model (Text Corpus — JSONL)
* **Format:** One JSON object per line:
  ```json
  {"id": "...", "source": "...", "license": "...", "domain": "cs|programming|math|study_skills|academic|qa", "lang": "en", "text": "..."}
  ```
* **Target Domains:** Computer Science, Programming, Mathematics, Study Skills, General Academic Explanations, Learning Guidance, Educational Q&A.

---

## 2. Candidate Public Dataset License Inventory

| Dataset | Model Type | Official Source | License | Downloaded in Repo? |
|---|---|---|---|---|
| UCI Student Performance | Tabular (Performance / Risk) | https://archive.ics.uci.edu/dataset/320/student+performance | CC BY 4.0 | **NO** |
| Open University Learning Analytics (OULAD) | Tabular (Performance / Risk / Temporal) | https://analyse.kmi.open.ac.uk/open_dataset | CC BY 4.0 | **NO** |
| SciQ (Science/CS/Math Q&A) | Language (Q&A) | https://allenai.org/data/sciq | CC BY-NC 3.0 *(verify commercial needs)* | **NO** |
| Wikipedia (CS / Math / Study Skills subset) | Language (Explanations) | https://dumps.wikimedia.org/ | CC BY-SA 4.0 | **NO** |
| Stack Exchange Academic/CS/Math Q&A | Language (Q&A / Explanations) | https://archive.org/details/stackexchange | CC BY-SA 4.0 | **NO** |
| OpenStax Textbooks (Math / CS / College Success) | Language (Guidance / Textbooks) | https://openstax.org/subjects | CC BY 4.0 | **NO** |

> **Privacy Rule:** Never ingest private StudyPilot student records without explicit institutional authorization, anonymization, and IRB/ethics review.

---

## 3. Data Sufficiency Report (Current State)

| Model | Available Data in Repo | Minimum Recommended Data | Verdict |
|---|---|---|---|
| Academic Performance Prediction | **0 real labeled rows** (pipeline & tests ready) | 5,000+ rows across multiple terms (with `student_id` + `term_index` for leakage-free splits) | **INSUFFICIENT — download OULAD / UCI first** |
| Academic Risk Classification | **0 real labeled rows** (pipeline & tests ready) | 5,000+ rows with balanced/stratified support classes & temporal holdout | **INSUFFICIENT — download OULAD / UCI first** |
| StudyPilot Academic Language Model | **0 corpus documents** (pipeline & tests ready) | 50M+ clean tokens for small LM fine-tuning (1B+ tokens for training from scratch) | **INSUFFICIENT — curate licensed OpenStax/Wikipedia/SciQ corpus first** |

---

## 4. Pipeline Usage

```powershell
# 1. Inspect collection manifest & download instructions
python apps/api/ml/datasets/collect_sources.py

# 2. Clean, redact PII, deduplicate, and create deterministic train/val/test splits
python apps/api/ml/datasets/clean_pipeline.py tabular --input raw/students.csv --out processed/tabular --target target_final_score --group-col student_id --time-col term_index
python apps/api/ml/datasets/clean_pipeline.py text --input raw/corpus.jsonl --out processed/language

# 3. Validate splits, check leakage/PII, and print quality statistics JSON
python apps/api/ml/datasets/validate_datasets.py tabular --dir processed/tabular --target target_final_score --group-col student_id
python apps/api/ml/datasets/validate_datasets.py text --dir processed/language
```
