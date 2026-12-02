from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import ClassSection, Lecturer, LecturerCourse
from schemas.dss import ClassInputDSS, EligibleLecturer


def read_scenario(db: Session, term: str | None = None):
    # Read classes, their sessions, and eligibility from one database snapshot.
    db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
    statement = select(ClassSection).order_by(ClassSection.class_id)
    if term is not None:
        statement = statement.where(ClassSection.term == term)
    classes = db.scalars(statement).all()
    course_ids = {record.course_id for record in classes if record.course_id}
    eligibility = db.execute(
        select(LecturerCourse, Lecturer)
        .join(Lecturer, Lecturer.lecturer_id == LecturerCourse.lecturer_id)
        .where(LecturerCourse.course_id.in_(course_ids))
        .order_by(LecturerCourse.lecturer_id)
    ).all()
    return classes, eligibility


def get_dss_inputs(db: Session, term: str | None = None) -> list[ClassInputDSS]:
    classes, eligibility = read_scenario(db, term)
    candidates = defaultdict(list)
    for relation, _ in eligibility:
        candidates[relation.course_id].append(EligibleLecturer(
            lecturer_id=relation.lecturer_id,
            teaching_count=relation.teaching_count or 0,
            role=relation.role,
        ))

    return [
        ClassInputDSS(
            class_id=record.class_id, term=record.term, course_id=record.course_id,
            day=record.day, time=record.time, period=record.period, room=record.room,
            sessions=record.sessions, eligible_lecturers=candidates[record.course_id],
        )
        for record in classes
    ]
