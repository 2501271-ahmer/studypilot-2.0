import heapq
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ..models.schema import (
    Assignment,
    AttendanceRecord,
    Course,
    GradeRecord,
    Submission,
    Task,
    User,
)
from .dsa_bridge import days_left


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _csv_safe(val: Any) -> str:
    s = str(val if val is not None else "")
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        s = "'" + s
    if "," in s or '"' in s or "\n" in s:
        s = '"' + s.replace('"', '""') + '"'
    return s


def compute_student_intelligence(db: Session, student: User) -> Dict[str, Any]:
    """
    Build an explainable, advisory-only Student Intelligence report.
    SECURITY & FAIRNESS PRINCIPLES:
      1. Strictly separates measured academic facts from estimated support indicators.
      2. Never treats missing records as poor performance (weights re-normalize over
         observed signals only; if zero signals exist, returns 'insufficient_data').
      3. Never punishes, suspends, or permanently labels a student.
    """
    courses = (
        db.query(Course)
        .filter(Course.institution_id == student.institution_id, Course.owner_id == student.id)
        .order_by(Course.code)
        .all()
    )
    course_by_id = {c.id: c for c in courses}

    # All tasks (measured workload + missed deadlines)
    tasks = (
        db.query(Task)
        .filter(Task.institution_id == student.institution_id, Task.owner_id == student.id, Task.status != "deleted")
        .all()
    )
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.status in ("completed", "completed_late"))
    pending_tasks = [t for t in tasks if t.status == "pending"]
    missed_deadlines = sum(1 for t in pending_tasks if days_left(t.deadline) < 0)
    workload_next_7d = round(
        sum(float(t.remaining_hours or 0.0) for t in pending_tasks if 0 <= days_left(t.deadline) <= 7),
        1,
    )
    workload_total_pending = round(sum(float(t.remaining_hours or 0.0) for t in pending_tasks), 1)
    task_completion_pct: Optional[float] = round(100.0 * completed_tasks / total_tasks, 1) if total_tasks > 0 else None

    # Attendance records
    att_rows = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.institution_id == student.institution_id, AttendanceRecord.student_id == student.id)
        .all()
    )
    att_total = len(att_rows)
    att_present = sum(1 for r in att_rows if r.status in ("present", "late"))
    attendance_pct: Optional[float] = round(100.0 * att_present / att_total, 1) if att_total > 0 else None

    # Grades & GPA trend (chronological)
    grade_rows = (
        db.query(GradeRecord)
        .filter(GradeRecord.institution_id == student.institution_id, GradeRecord.student_id == student.id)
        .order_by(GradeRecord.updated_at.asc(), GradeRecord.id.asc())
        .all()
    )
    gpa_value: Optional[float] = None
    gpa_trend: List[Dict[str, Any]] = []
    if grade_rows:
        cum_weighted = 0.0
        cum_credits = 0.0
        for g in grade_rows:
            c = course_by_id.get(g.course_id)
            credits = float(c.credits if c and c.credits > 0 else 3)
            cum_weighted += float(g.grade_points) * credits
            cum_credits += credits
            running_gpa = round(cum_weighted / cum_credits, 2) if cum_credits > 0 else 0.0
            gpa_trend.append(
                {
                    "course_code": c.code if c else f"COURSE-{g.course_id}",
                    "letter_grade": g.letter_grade,
                    "grade_points": round(float(g.grade_points), 2),
                    "credits": int(credits),
                    "cumulative_gpa": running_gpa,
                    "recorded_at": g.updated_at.isoformat() if g.updated_at else "",
                }
            )
        gpa_value = round(cum_weighted / cum_credits, 2) if cum_credits > 0 else None

    # Submissions (assignments / quizzes / tests)
    sub_rows = (
        db.query(Submission)
        .filter(Submission.institution_id == student.institution_id, Submission.student_id == student.id)
        .all()
    )
    assign_ids = [s.assignment_id for s in sub_rows]
    assign_map: Dict[int, Assignment] = {}
    if assign_ids:
        for a in db.query(Assignment).filter(Assignment.id.in_(assign_ids)).all():
            assign_map[a.id] = a

    graded_scores: List[float] = []
    for s in sub_rows:
        if s.marks is not None:
            a = assign_map.get(s.assignment_id)
            max_m = float(a.max_marks if a and a.max_marks and a.max_marks > 0 else 100.0)
            graded_scores.append(_clamp(100.0 * float(s.marks) / max_m))
    assessment_avg_pct: Optional[float] = (
        round(sum(graded_scores) / len(graded_scores), 1) if graded_scores else None
    )

    # Identify missing data fields (NEVER penalized!)
    missing_fields: List[str] = []
    if attendance_pct is None:
        missing_fields.append("attendance")
    if gpa_value is None:
        missing_fields.append("grades_gpa")
    if assessment_avg_pct is None:
        missing_fields.append("quiz_test_results")
    if task_completion_pct is None:
        missing_fields.append("task_completion")

    # Compute explainable support indicator ONLY over observed signals
    raw_signals: List[Tuple[str, float, float, str, str]] = []
    # (factor_name, raw_risk_0_100, base_weight, measured_label, explanation)
    if attendance_pct is not None:
        att_risk = 0.0 if attendance_pct >= 85.0 else _clamp((85.0 - attendance_pct) * 2.5)
        raw_signals.append(
            (
                "Attendance",
                att_risk,
                0.28,
                f"{attendance_pct}% ({att_present}/{att_total} sessions)",
                "Below 75% attendance can make coursework harder to keep up with."
                if attendance_pct < 75.0
                else "Attendance is healthy and consistent.",
            )
        )
    if gpa_value is not None:
        gpa_risk = 0.0 if gpa_value >= 3.2 else _clamp((3.2 - gpa_value) * 40.0)
        raw_signals.append(
            (
                "GPA Standing",
                gpa_risk,
                0.27,
                f"{gpa_value:.2f} / 4.00",
                "Current GPA suggests extra practice in core subjects could help."
                if gpa_value < 2.5
                else "GPA is on a steady track.",
            )
        )
    if assessment_avg_pct is not None:
        asm_risk = 0.0 if assessment_avg_pct >= 75.0 else _clamp((75.0 - assessment_avg_pct) * 2.0)
        raw_signals.append(
            (
                "Quiz & Assignment Scores",
                asm_risk,
                0.20,
                f"{assessment_avg_pct}% avg ({len(graded_scores)} graded)",
                "Graded assessments show room to reinforce recent topics."
                if assessment_avg_pct < 65.0
                else "Assessment scores show solid understanding.",
            )
        )
    if task_completion_pct is not None:
        missed_penalty = min(40.0, missed_deadlines * 15.0)
        work_risk = _clamp((100.0 - task_completion_pct) * 0.6 + missed_penalty)
        raw_signals.append(
            (
                "Completion & Deadlines",
                work_risk,
                0.25,
                f"{task_completion_pct}% done, {missed_deadlines} overdue",
                f"{missed_deadlines} overdue task(s) detected; breaking work into smaller steps may help."
                if missed_deadlines > 0
                else "Deadlines are currently under control.",
            )
        )

    total_base_weight = sum(s[2] for s in raw_signals)
    data_coverage_pct = round(100.0 * total_base_weight, 1)

    contributing_factors: List[Dict[str, Any]] = []
    if total_base_weight == 0.0:
        support_score: Optional[float] = None
        support_level = "insufficient_data"
    else:
        weighted_sum = 0.0
        for name, risk_val, base_w, measured_lbl, explanation in raw_signals:
            norm_w = base_w / total_base_weight
            pts = risk_val * norm_w
            weighted_sum += pts
            contributing_factors.append(
                {
                    "factor": name,
                    "measured_value": measured_lbl,
                    "weight_pct": round(norm_w * 100.0, 1),
                    "signal_score": round(risk_val, 1),
                    "contribution_points": round(pts, 1),
                    "explanation": explanation,
                }
            )
        contributing_factors.sort(key=lambda x: -x["contribution_points"])
        support_score = round(_clamp(weighted_sum), 1)
        if support_score >= 55.0:
            support_level = "support_recommended"
        elif support_score >= 28.0:
            support_level = "check_in_suggested"
        else:
            support_level = "on_track"

    # Weak subject identification (strictly from recorded facts)
    att_by_course: Dict[int, List[AttendanceRecord]] = {}
    for r in att_rows:
        att_by_course.setdefault(r.course_id, []).append(r)
    grade_by_course: Dict[int, GradeRecord] = {g.course_id: g for g in grade_rows}
    overdue_by_code: Dict[str, int] = {}
    for t in pending_tasks:
        if days_left(t.deadline) < 0:
            overdue_by_code[t.course_code.upper()] = overdue_by_code.get(t.course_code.upper(), 0) + 1

    weak_subjects: List[Dict[str, Any]] = []
    for c in courses:
        reasons: List[str] = []
        c_att = att_by_course.get(c.id, [])
        c_att_pct: Optional[float] = None
        if c_att:
            c_att_pct = round(100.0 * sum(1 for r in c_att if r.status in ("present", "late")) / len(c_att), 1)
            if c_att_pct < 75.0:
                reasons.append(f"Attendance {c_att_pct}% (below 75%)")
        c_grade = grade_by_course.get(c.id)
        if c_grade and float(c_grade.grade_points) < 2.5:
            reasons.append(f"Grade {c_grade.letter_grade} ({c_grade.grade_points:.2f} pts)")
        c_overdue = overdue_by_code.get(c.code.upper(), 0)
        if c_overdue > 0:
            reasons.append(f"{c_overdue} overdue task(s)")
        if reasons:
            weak_subjects.append(
                {
                    "course_id": c.id,
                    "course_code": c.code,
                    "course_name": c.name,
                    "attendance_pct": c_att_pct,
                    "letter_grade": c_grade.letter_grade if c_grade else None,
                    "overdue_tasks": c_overdue,
                    "reasons": reasons,
                }
            )

    # Advisory-only recommendations
    recommendations: List[Dict[str, Any]] = []
    if support_level == "insufficient_data":
        recommendations.append(
            {
                "priority": "info",
                "title": "Add academic records to unlock insights",
                "detail": "Missing data is never treated as low performance. Add courses, tasks, attendance, or grades to generate personalized guidance.",
                "advisory_only": True,
            }
        )
    if attendance_pct is not None and attendance_pct < 75.0:
        recommendations.append(
            {
                "priority": "high",
                "title": "Prioritize upcoming class attendance",
                "detail": f"Attendance is {attendance_pct}%. Attending the next few lectures and reviewing missed notes will help recover momentum.",
                "advisory_only": True,
            }
        )
    if missed_deadlines > 0:
        recommendations.append(
            {
                "priority": "high",
                "title": f"Clear {missed_deadlines} overdue task(s) first",
                "detail": "Use the priority queue to finish the shortest overdue task first, then split larger work into 45-minute study blocks.",
                "advisory_only": True,
            }
        )
    if workload_next_7d >= 16.0:
        recommendations.append(
            {
                "priority": "medium",
                "title": "Balance this week's heavy study load",
                "detail": f"{workload_next_7d} hours are due in the next 7 days. Spread sessions evenly across days to avoid last-minute burnout.",
                "advisory_only": True,
            }
        )
    if weak_subjects:
        top_names = ", ".join(ws["course_code"] for ws in weak_subjects[:3])
        recommendations.append(
            {
                "priority": "medium",
                "title": f"Schedule focused review for {top_names}",
                "detail": "Consider booking office hours or joining a study group for topics in these subjects.",
                "advisory_only": True,
            }
        )
    if not recommendations:
        recommendations.append(
            {
                "priority": "low",
                "title": "Keep up the steady progress",
                "detail": "Your recorded metrics look healthy. Continue reviewing notes weekly and tracking upcoming deadlines.",
                "advisory_only": True,
            }
        )

    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "student": {
            "id": student.id,
            "name": student.name,
            "username": student.username,
        },
        "measured_facts": {
            "courses_count": len(courses),
            "attendance_pct": attendance_pct,
            "attendance_sessions": att_total,
            "gpa": gpa_value,
            "graded_courses": len(grade_rows),
            "assessment_avg_pct": assessment_avg_pct,
            "graded_assessments": len(graded_scores),
            "tasks_total": total_tasks,
            "tasks_completed": completed_tasks,
            "task_completion_pct": task_completion_pct,
            "missed_deadlines": missed_deadlines,
            "workload_hours_next_7d": workload_next_7d,
            "workload_hours_total_pending": workload_total_pending,
            "missing_data_fields": missing_fields,
        },
        "estimated_indicators": {
            "label": "Estimated Advisory Support Indicator (NOT a grade or disciplinary score)",
            "support_indicator_score": support_score,
            "support_level": support_level,
            "data_coverage_pct": data_coverage_pct,
            "advisory_only": True,
            "requires_educator_review": support_level in ("support_recommended", "check_in_suggested"),
            "contributing_factors": contributing_factors,
        },
        "gpa_trend": gpa_trend,
        "weak_subjects": weak_subjects,
        "recommendations": recommendations,
    }


def build_support_priority_queue(reports: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Uses a binary heap (priority queue) to rank students who may benefit from
    advisory academic support. Students with 'insufficient_data' are excluded
    from priority alerts so missing records are never flagged as poor performance.
    """
    heap: List[Tuple[float, int, Dict[str, Any]]] = []
    for rep in reports:
        est = rep["estimated_indicators"]
        score = est["support_indicator_score"]
        if score is None:
            continue
        sid = rep["student"]["id"]
        # Negate score for max-heap ordering via Python's min-heap heapq
        heapq.heappush(heap, (-float(score), sid, rep))

    ordered: List[Dict[str, Any]] = []
    rank = 1
    while heap:
        neg_score, _sid, rep = heapq.heappop(heap)
        ordered.append(
            {
                "queue_rank": rank,
                "student": rep["student"],
                "support_indicator_score": round(-neg_score, 1),
                "support_level": rep["estimated_indicators"]["support_level"],
                "data_coverage_pct": rep["estimated_indicators"]["data_coverage_pct"],
                "top_factor": (
                    rep["estimated_indicators"]["contributing_factors"][0]["factor"]
                    if rep["estimated_indicators"]["contributing_factors"]
                    else None
                ),
                "advisory_only": True,
                "requires_educator_review": rep["estimated_indicators"]["requires_educator_review"],
            }
        )
        rank += 1
    return ordered


def render_report_csv(report: Dict[str, Any]) -> str:
    mf = report["measured_facts"]
    est = report["estimated_indicators"]
    lines = ["section,metric,value,note"]
    lines.append(f"student,name,{_csv_safe(report['student']['name'])},")
    lines.append(f"measured_fact,attendance_pct,{_csv_safe(mf['attendance_pct'])},{mf['attendance_sessions']} sessions")
    lines.append(f"measured_fact,gpa,{_csv_safe(mf['gpa'])},{mf['graded_courses']} graded courses")
    lines.append(f"measured_fact,assessment_avg_pct,{_csv_safe(mf['assessment_avg_pct'])},{mf['graded_assessments']} graded")
    lines.append(f"measured_fact,task_completion_pct,{_csv_safe(mf['task_completion_pct'])},{mf['tasks_completed']}/{mf['tasks_total']}")
    lines.append(f"measured_fact,missed_deadlines,{mf['missed_deadlines']},")
    lines.append(f"measured_fact,workload_hours_next_7d,{mf['workload_hours_next_7d']},")
    lines.append(
        f"estimated_indicator,support_indicator_score,{_csv_safe(est['support_indicator_score'])},advisory_only=true;level={est['support_level']}"
    )
    for f in est["contributing_factors"]:
        lines.append(
            f"factor,{_csv_safe(f['factor'])},{f['contribution_points']},{_csv_safe(f['measured_value'])}"
        )
    for ws in report["weak_subjects"]:
        lines.append(
            f"weak_subject,{_csv_safe(ws['course_code'])},{_csv_safe(ws['course_name'])},{_csv_safe('; '.join(ws['reasons']))}"
        )
    for rec in report["recommendations"]:
        lines.append(
            f"recommendation,{_csv_safe(rec['priority'])},{_csv_safe(rec['title'])},{_csv_safe(rec['detail'])}"
        )
    return "\n".join(lines) + "\n"
