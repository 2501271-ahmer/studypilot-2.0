"""One-time, idempotent ETL importing StudyPilot v1 pipe-delimited CSVs into StudyPilot 2.0 DB."""
import os
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = API_ROOT.parents[1]
SNAPSHOT_DIR = REPO_ROOT / "backups" / "v1_snapshot"

sys.path.insert(0, str(API_ROOT))

from app.core.database import Base, SessionLocal, engine
from app.models.schema import Course, Institution, StudentProfile, Task, User


def migrate(snapshot_dir: Path = SNAPSHOT_DIR):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        inst = db.query(Institution).filter(Institution.slug == "default").first()
        if not inst:
            inst = Institution(name="Default Institution", slug="default")
            db.add(inst)
            db.commit()
            db.refresh(inst)

        students_file = snapshot_dir / "students.csv"
        if not students_file.exists():
            print(f"[SKIP] {students_file} not found")
            return

        id_map = {}
        imported_users = imported_courses = imported_tasks = skipped = 0

        lines = students_file.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]
        for line in lines:
            if not line.strip():
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) == 6:
                v1_id, name, username, pw_hash, email, role = parts
            elif len(parts) == 5:
                v1_id, username, pw_hash, email, role = parts
                name = username
            else:
                skipped += 1
                continue

            existing = db.query(User).filter(User.institution_id == inst.id, User.username == username).first()
            if existing:
                id_map[int(v1_id)] = existing.id
                continue
            user = User(
                institution_id=inst.id,
                name=name or username,
                username=username,
                email=(email or f"{username}@local.invalid").lower(),
                password_hash=pw_hash,
                role="student" if role not in ("admin", "student") else role,
                needs_rehash=True,
            )
            db.add(user)
            db.flush()
            id_map[int(v1_id)] = user.id
            imported_users += 1

            # Import profile
            pf_file = snapshot_dir / f"profile_student_{v1_id}.csv"
            deg = uni = ""
            sem = 1
            if pf_file.exists():
                pl = pf_file.read_text(encoding="utf-8", errors="ignore").splitlines()
                if len(pl) >= 2:
                    pp = [p.strip() for p in pl[1].split("|")]
                    if len(pp) == 3:
                        deg, uni = pp[0], pp[1]
                        sem = int(pp[2]) if pp[2].isdigit() else 1
            db.add(StudentProfile(user_id=user.id, degree=deg, university=uni, semester=sem))

            # Import courses
            c_map = {}
            cf = snapshot_dir / f"courses_student_{v1_id}.csv"
            if cf.exists():
                for cl in cf.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]:
                    cp = [p.strip() for p in cl.split("|")]
                    if len(cp) != 4:
                        skipped += 1
                        continue
                    code, cname, creds, diff = cp
                    try:
                        c = Course(
                            institution_id=inst.id,
                            owner_id=user.id,
                            code=code.upper(),
                            name=cname,
                            credits=max(1, min(6, int(creds))),
                            difficulty=max(1, min(3, int(diff))),
                        )
                        db.add(c)
                        db.flush()
                        c_map[code.upper()] = c.id
                        imported_courses += 1
                    except Exception:
                        skipped += 1

            # Import tasks
            tf = snapshot_dir / f"tasks_student_{v1_id}.csv"
            if tf.exists():
                for tl in tf.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]:
                    tp = [p.strip() for p in tl.split("|")]
                    if len(tp) != 9:
                        skipped += 1
                        continue
                    _, cid, title, deadline, est, diff, cred, comp, rem = tp
                    try:
                        est_f = float(est)
                        rem_f = 0.0 if comp == "1" else max(0.0, min(est_f, float(rem)))
                        db.add(
                            Task(
                                institution_id=inst.id,
                                owner_id=user.id,
                                course_id=c_map.get(cid.upper()),
                                course_code=cid.upper(),
                                title=title,
                                deadline=deadline,
                                estimated_hours=est_f,
                                remaining_hours=rem_f,
                                difficulty=max(1, min(3, int(diff))),
                                credit_hours=max(1, min(6, int(cred))),
                                status="completed" if comp == "1" else "pending",
                            )
                        )
                        imported_tasks += 1
                    except Exception:
                        skipped += 1

        db.commit()
        print(f"[MIGRATION OK] users={imported_users}, courses={imported_courses}, tasks={imported_tasks}, skipped={skipped}")
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
