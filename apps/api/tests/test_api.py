import os
import sys
import tempfile
from pathlib import Path

# Isolate test DB
tmp_db = Path(tempfile.gettempdir()) / "studypilot_v2_test.db"
if tmp_db.exists():
    tmp_db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.as_posix()}"

API_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_ROOT))

from fastapi.testclient import TestClient
from app.main import app


def run_tests():
    client = TestClient(app)

    # 1. Health
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["ok"] is True

    # 2. Auth register & me
    r = client.post(
        "/api/v1/auth/register",
        json={"name": "Test Student", "username": "tstudent", "email": "tstudent@example.com", "password": "Password@123"},
    )
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    r = client.get("/api/v1/auth/me", headers=h)
    assert r.status_code == 200 and r.json()["role"] == "student"

    # 3. RBAC blocks student from institution admin endpoints
    r = client.get("/api/v1/institution/stats", headers=h)
    assert r.status_code == 403

    # 4. Courses CRUD (create, edit, list)
    c1 = client.post("/api/v1/courses", json={"code": "CS101", "name": "Intro CS", "credits": 3, "difficulty": 2}, headers=h)
    c2 = client.post("/api/v1/courses", json={"code": "CS201", "name": "Data Structures", "credits": 3, "difficulty": 3}, headers=h)
    assert c1.status_code == 201 and c2.status_code == 201
    c1_id = c1.json()["id"]
    upd = client.patch(f"/api/v1/courses/{c1_id}", json={"name": "Intro to CS"}, headers=h)
    assert upd.status_code == 200 and upd.json()["name"] == "Intro to CS"

    # 5. DAG prerequisites + cycle rejection
    e1 = client.post("/api/v1/graph/prereq", json={"prereq_code": "CS101", "course_code": "CS201"}, headers=h)
    assert e1.status_code == 200
    e_cyc = client.post("/api/v1/graph/prereq", json={"prereq_code": "CS201", "course_code": "CS101"}, headers=h)
    assert e_cyc.status_code == 409

    # 6. Tasks CRUD + edit + undo/redo
    t1 = client.post(
        "/api/v1/tasks",
        json={"course_code": "CS201", "title": "Binary Tree Assignment", "deadline": "2026-12-30", "estimated_hours": 6.0, "difficulty": 3},
        headers=h,
    )
    assert t1.status_code == 201
    tid = t1.json()["id"]
    assert client.patch(f"/api/v1/tasks/{tid}", json={"remaining_hours": 4.0}, headers=h).json()["remaining_hours"] == 4.0
    assert client.delete(f"/api/v1/tasks/{tid}", headers=h).status_code == 200
    assert client.post("/api/v1/tasks/undo", headers=h).status_code == 200
    assert client.post("/api/v1/tasks/redo", headers=h).status_code == 200
    assert client.post("/api/v1/tasks/undo", headers=h).status_code == 200

    # 7. Intelligence, Range, Plan, Search (fuzzy), ML, AI breakdown
    assert client.get("/api/v1/search?q=binry&fuzzy=true", headers=h).json()["results"][0]["id"] == tid
    assert len(client.get("/api/v1/range?from_date=2026-12-01&to_date=2026-12-31", headers=h).json()["results"]) == 1
    assert len(client.get("/api/v1/plan?profile=exam_prep", headers=h).json()["tasks"]) == 1
    assert client.get("/api/v1/analytics", headers=h).status_code == 200
    assert client.get("/api/v1/ml/status", headers=h).status_code == 200
    assert client.get("/api/v1/ml/predictions", headers=h).status_code == 200
    bd = client.post("/api/v1/ai/tasks/breakdown", json={"title": "Final Project", "estimated_hours": 8.0}, headers=h)
    assert bd.status_code == 200 and len(bd.json()["subtasks"]) >= 2

    # 8. Forgot-password OTP request, Announcements (RBAC: student blocked), Study Notes (RAG)
    otp_r = client.post("/api/v1/auth/forgot/start", json={"username": "tstudent", "email": "tstudent@example.com"})
    assert otp_r.status_code == 200 and "masked_email" in otp_r.json()
    ann_denied = client.post("/api/v1/institution/announcements", json={"title": "Midterm Notice", "body": "Starts Monday"}, headers=h)
    assert ann_denied.status_code == 403
    note = client.post("/api/v1/ai/notes", json={"course_code": "CS201", "title": "AVL Notes", "content": "LL RR LR RL rotations"}, headers=h)
    assert note.status_code == 201
    nid = note.json()["id"]
    assert len(client.get("/api/v1/ai/notes", headers=h).json()) == 1
    assert client.delete(f"/api/v1/ai/notes/{nid}", headers=h).status_code == 200

    # 9. Role-aware registration (Teacher) & Academic module endpoints
    t_reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Prof Ali", "username": "profali", "email": "profali@example.com", "password": "Password@123", "role": "teacher"},
    )
    assert t_reg.status_code == 201 and t_reg.json()["user"]["role"] == "teacher"
    t_tok = t_reg.json()["access_token"]
    th = {"Authorization": f"Bearer {t_tok}"}

    ann = client.post("/api/v1/institution/announcements", json={"title": "Midterm Notice", "body": "Starts Monday"}, headers=th)
    assert ann.status_code == 201
    assert len(client.get("/api/v1/institution/announcements", headers=h).json()) == 1

    # Login role mismatch rejected cleanly (403)
    bad_role = client.post("/api/v1/auth/login", json={"username": "tstudent", "password": "Password@123", "expected_role": "teacher"})
    assert bad_role.status_code == 403

    # Teacher creates assignment; student submits; teacher grades
    a1 = client.post("/api/v1/academic/assignments", json={"course_id": c1_id, "title": "Quiz 1", "due_date": "2026-12-30", "max_marks": 20}, headers=th)
    assert a1.status_code == 201
    aid = a1.json()["id"]
    sub = client.post("/api/v1/academic/submissions", json={"assignment_id": aid, "content": "My answers"}, headers=h)
    assert sub.status_code == 201
    gr = client.patch(f"/api/v1/academic/submissions/{sub.json()['id']}/grade", json={"marks": 18, "feedback": "Well done"}, headers=th)
    assert gr.status_code == 200 and gr.json()["status"] == "graded"

    # Attendance, Grades, Skills, Study Groups, Notifications
    assert client.post("/api/v1/academic/attendance", json={"course_id": c1_id, "session_date": "2026-12-27", "status": "present"}, headers=h).status_code == 201
    assert client.post("/api/v1/academic/grades", json={"course_id": c1_id, "letter_grade": "A"}, headers=h).status_code == 201
    assert client.post("/api/v1/academic/skills", json={"name": "Python", "level": 4}, headers=h).status_code == 201
    assert client.post("/api/v1/academic/study-groups", json={"name": "DSA Crew", "course_id": c1_id}, headers=h).status_code == 201
    assert len(client.get("/api/v1/academic/notifications", headers=h).json()) >= 1

    print("ALL FASTAPI INTEGRATION TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
