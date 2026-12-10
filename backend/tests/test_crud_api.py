"""Kiểm thử API thêm/sửa/xoá trên SQLite trong bộ nhớ (không cần PostgreSQL)."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.connection import Base, get_db
from main import app


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    def override():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def session(day=2, start=405, end=550, weeks=(1, 2, 3)):
    return {"session_no": 1, "day": day, "start_minute": start, "end_minute": end, "weeks": list(weeks), "session_periods": 3}


def seed(client):
    assert client.post("/api/courses/", json={"course_id": "IT1", "course_name": "Nhập môn"}).status_code == 201
    for lid in ("GV1", "GV2"):
        assert client.post("/api/lecturers/", json={"lecturer_id": lid, "lecture_name": lid}).status_code == 201
    for cid, sess in (("C1", session()), ("C2", session()), ("C3", session(day=3))):
        body = {"class_id": cid, "term": "20261", "course_id": "IT1", "max_capacity": 50, "sessions": [sess]}
        assert client.post("/api/classes/", json=body).status_code == 201


def test_course_lecturer_update(client):
    seed(client)
    r = client.put("/api/courses/IT1", json={"course_name": "Nhập môn CNTT", "lt_bt": 3})
    assert r.status_code == 200 and r.json()["course_name"] == "Nhập môn CNTT"
    r = client.put("/api/lecturers/GV1", json={"email": "gv1@hust.edu.vn"})
    assert r.json()["email"] == "gv1@hust.edu.vn"
    assert client.post("/api/courses/", json={"course_id": "IT1"}).status_code == 400


def test_lecturer_course_crud(client):
    seed(client)
    r = client.post("/api/lecturer-courses/", json={"lecturer_id": "GV1", "course_id": "IT1", "role": "COORDINATOR"})
    assert r.status_code == 201 and r.json()["course_name"] == "Nhập môn"
    assert client.post("/api/lecturer-courses/", json={"lecturer_id": "GV1", "course_id": "IT1"}).status_code == 400
    assert client.post("/api/lecturer-courses/", json={"lecturer_id": "GV1", "course_id": "IT1", "role": "BOSS"}).status_code == 422
    r = client.put("/api/lecturer-courses/GV1/IT1", json={"role": "SECRETARY", "teaching_count": 4})
    assert r.json()["role"] == "SECRETARY" and r.json()["teaching_count"] == 4
    assert len(client.get("/api/lecturer-courses/?course_id=IT1").json()) == 1
    assert client.delete("/api/lecturer-courses/GV1/IT1").status_code == 204
    assert client.get("/api/lecturer-courses/?lecturer_id=GV1").json() == []


def test_assignment_rules(client):
    seed(client)
    # Chưa gán môn → không được phân công.
    r = client.put("/api/assignments/C1", json={"lecturer_id": "GV1"})
    assert r.status_code == 422
    client.post("/api/lecturer-courses/", json={"lecturer_id": "GV1", "course_id": "IT1"})
    assert client.put("/api/assignments/C1", json={"lecturer_id": "GV1"}).status_code == 200
    # C2 trùng lịch với C1 → 409; C3 khác ngày → được.
    r = client.put("/api/assignments/C2", json={"lecturer_id": "GV1"})
    assert r.status_code == 409 and "C1" in r.json()["detail"]
    assert client.put("/api/assignments/C3", json={"lecturer_id": "GV1"}).status_code == 200
    rows = client.get("/api/assignments/?term=20261").json()
    assert {(r["class_id"], r["lecturer_id"]) for r in rows} == {("C1", "GV1"), ("C3", "GV1")}
    assert client.delete("/api/assignments/C3/GV1").status_code == 204
    assert len(client.get("/api/assignments/?term=20261").json()) == 1


def test_bulk_save_replaces_and_clear(client):
    seed(client)
    client.post("/api/lecturer-courses/", json={"lecturer_id": "GV1", "course_id": "IT1"})
    client.put("/api/assignments/C1", json={"lecturer_id": "GV1"})
    plan = {"term": "20261", "assignments": [{"class_id": "C1", "lecturer_id": "GV2"}, {"class_id": "C2", "lecturer_id": "GV1"}]}
    r = client.post("/api/assignments/bulk", json=plan)
    assert r.status_code == 200 and r.json() == {"term": "20261", "saved": 2, "replaced": 1}
    rows = {(r["class_id"], r["lecturer_id"]) for r in client.get("/api/assignments/?term=20261").json()}
    assert rows == {("C1", "GV2"), ("C2", "GV1")}
    bad = {"term": "20252", "assignments": [{"class_id": "C1", "lecturer_id": "GV1"}]}
    assert client.post("/api/assignments/bulk", json=bad).status_code == 422
    assert client.delete("/api/assignments/?term=20261").json()["replaced"] == 2
    assert client.get("/api/assignments/?term=20261").json() == []


def test_delete_blocked_by_dependents(client):
    seed(client)
    client.post("/api/lecturer-courses/", json={"lecturer_id": "GV1", "course_id": "IT1"})
    client.put("/api/assignments/C1", json={"lecturer_id": "GV1"})

    r = client.delete("/api/lecturers/GV1")
    assert r.status_code == 409 and "1 môn có thể dạy" in r.json()["detail"] and "1 lớp đã phân công" in r.json()["detail"]
    assert client.delete("/api/courses/IT1").status_code == 409
    assert client.delete("/api/classes/C1").status_code == 409

    # Gỡ phụ thuộc rồi xoá được.
    client.delete("/api/assignments/C1/GV1")
    assert client.delete("/api/classes/C1").status_code == 204
    client.delete("/api/lecturer-courses/GV1/IT1")
    assert client.delete("/api/lecturers/GV1").status_code == 204
    assert client.delete("/api/lecturers/GV2").status_code == 204
    for cid in ("C2", "C3"):
        assert client.delete(f"/api/classes/{cid}").status_code == 204
    assert client.delete("/api/courses/IT1").status_code == 204


def test_class_update_sessions(client):
    seed(client)
    r = client.put("/api/classes/C1", json={"sessions": [session(day=5, start=780, end=925, weeks=(4, 5))]})
    assert r.status_code == 200
    body = r.json()
    assert body["day"] == "5" and body["time"] == "1300-1525" and body["weeks"] == "4,5"
    bad = client.put("/api/classes/C1", json={"sessions": [session(start=600, end=500)]})
    assert bad.status_code == 422
