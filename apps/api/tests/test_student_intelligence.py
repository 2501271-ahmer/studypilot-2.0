import os
import sys
import tempfile
from pathlib import Path

tmp_db = Path(tempfile.gettempdir()) / "studypilot_v2_student_intel_test.db"
if tmp_db.exists():
    tmp_db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.as_posix()}"

API_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_ROOT))

from fastapi.testclient import TestClient
from app.core.database import SessionLocal
from app.main import app
from app.models.schema import AuditLog, Institution, User


def run_student_intel_tests():
    client = TestClient(app)

    # Register empty-record student (s_empty) -> missing data MUST NOT be penalized
    r_empty = client.post(
        "/api/v1/auth/register",
        json={"name": "New Student", "username": "sempty", "email": "sempty@inst1.edu", "password": "Password@123"},
    )
    assert r_empty.status_code == 201
    h_empty = {"Authorization": f"Bearer {r_empty.json()['access_token']}"}
    empty_id = r_empty.json()["user"]["id"]

    rep_empty = client.get("/api/v1/student-intelligence/me", headers=h_empty)
    assert rep_empty.status_code == 200
    body_empty = rep_empty.json()
    assert body_empty["estimated_indicators"]["support_level"] == "insufficient_data"
    assert body_empty["estimated_indicators"]["support_indicator_score"] is None
    assert body_empty["estimated_indicators"]["data_coverage_pct"] == 0.0
    assert body_empty["estimated_indicators"]["advisory_only"] is True
    assert len(body_empty["measured_facts"]["missing_data_fields"]) == 4

    # Register active student (s_risk) with low attendance, low grade, overdue task
    r_risk = client.post(
        "/api/v1/auth/register",
        json={"name": "Risk Student", "username": "srisk", "email": "srisk@inst1.edu", "password": "Password@123"},
    )
    assert r_risk.status_code == 201
    h_risk = {"Authorization": f"Bearer {r_risk.json()['access_token']}"}
    risk_id = r_risk.json()["user"]["id"]

    c1 = client.post("/api/v1/courses", json={"code": "CS201", "name": "Data Structures", "credits": 4, "difficulty": 3}, headers=h_risk)
    assert c1.status_code == 201
    cid = c1.json()["id"]

    # 2 absent, 1 present -> 33.3% attendance
    client.post("/api/v1/academic/attendance", json={"course_id": cid, "session_date": "2026-12-01", "status": "absent"}, headers=h_risk)
    client.post("/api/v1/academic/attendance", json={"course_id": cid, "session_date": "2026-12-02", "status": "absent"}, headers=h_risk)
    client.post("/api/v1/academic/attendance", json={"course_id": cid, "session_date": "2026-12-03", "status": "present"}, headers=h_risk)

    # Low grade + overdue task
    client.post("/api/v1/academic/grades", json={"course_id": cid, "letter_grade": "D"}, headers=h_risk)
    client.post("/api/v1/tasks", json={"course_code": "CS201", "title": "Overdue Lab", "deadline": "2025-01-01", "estimated_hours": 5.0, "difficulty": 3}, headers=h_risk)

    rep_risk = client.get("/api/v1/student-intelligence/me", headers=h_risk).json()
    assert rep_risk["measured_facts"]["attendance_pct"] == 33.3
    assert rep_risk["measured_facts"]["missed_deadlines"] == 1
    assert rep_risk["estimated_indicators"]["support_level"] == "support_recommended"
    assert rep_risk["estimated_indicators"]["support_indicator_score"] >= 55.0
    assert len(rep_risk["estimated_indicators"]["contributing_factors"]) == 3
    assert len(rep_risk["weak_subjects"]) == 1 and rep_risk["weak_subjects"][0]["course_code"] == "CS201"
    assert len(rep_risk["gpa_trend"]) == 1
    assert rep_risk["recommendations"][0]["advisory_only"] is True

    # Downloadable CSV & JSON reports
    csv_r = client.get("/api/v1/student-intelligence/me/report.csv", headers=h_risk)
    assert csv_r.status_code == 200 and "attachment;" in csv_r.headers["content-disposition"]
    assert "measured_fact,attendance_pct,33.3" in csv_r.text
    json_r = client.get("/api/v1/student-intelligence/me/report.json", headers=h_risk)
    assert json_r.status_code == 200 and "attachment;" in json_r.headers["content-disposition"]

    # Privacy protection: student cannot view another student or support queue
    assert client.get(f"/api/v1/student-intelligence/students/{risk_id}", headers=h_empty).status_code == 403
    assert client.get("/api/v1/student-intelligence/support-queue", headers=h_empty).status_code == 403

    # Teacher in same institution CAN view support queue (missing-data student excluded!)
    r_teacher = client.post(
        "/api/v1/auth/register",
        json={"name": "Prof One", "username": "prof1", "email": "prof1@inst1.edu", "password": "Password@123", "role": "teacher"},
    )
    h_teacher = {"Authorization": f"Bearer {r_teacher.json()['access_token']}"}
    q = client.get("/api/v1/student-intelligence/support-queue", headers=h_teacher)
    assert q.status_code == 200
    qd = q.json()
    assert qd["advisory_only"] is True
    assert qd["insufficient_data_count"] == 1
    assert len(qd["queue"]) == 1 and qd["queue"][0]["student"]["id"] == risk_id
    assert qd["queue"][0]["queue_rank"] == 1

    # Cross-institution isolation: teacher in Institution 2 cannot access Institution 1 student
    db = SessionLocal()
    inst2 = Institution(name="Other Uni", slug="other-uni")
    db.add(inst2)
    db.flush()
    db.commit()
    db.close()
    r_t2 = client.post(
        "/api/v1/auth/register",
        json={"name": "Prof Two", "username": "prof2", "email": "prof2@inst2.edu", "password": "Password@123", "role": "teacher", "institution_slug": "other-uni"},
    )
    h_t2 = {"Authorization": f"Bearer {r_t2.json()['access_token']}"}
    assert client.get(f"/api/v1/student-intelligence/students/{risk_id}", headers=h_t2).status_code == 403
    assert client.get("/api/v1/student-intelligence/support-queue", headers=h_t2).json()["queue"] == []

    # Verify audit logs recorded report downloads and queue access
    db = SessionLocal()
    actions = {a.action for a in db.query(AuditLog).all()}
    assert "intelligence_report_downloaded" in actions
    assert "support_queue_viewed" in actions
    db.close()

    print("ALL STUDENT INTELLIGENCE ENGINE TESTS PASSED!")


if __name__ == "__main__":
    run_student_intel_tests()
