from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import models
from schemas.lecturer_course import LecturerCourseCreate, LecturerCourseUpdate


def _to_dict(relation: models.LecturerCourse, lecturer: models.Lecturer | None, course: models.Course | None) -> dict:
    return {
        "lecturer_id": relation.lecturer_id,
        "course_id": relation.course_id,
        "teaching_count": relation.teaching_count,
        "role": relation.role,
        "lecturer_name": lecturer.lecture_name if lecturer else None,
        "course_name": course.course_name if course else None,
    }


def list_relations(db: Session, lecturer_id: Optional[str] = None, course_id: Optional[str] = None) -> list[dict]:
    statement = (
        select(models.LecturerCourse, models.Lecturer, models.Course)
        .outerjoin(models.Lecturer, models.Lecturer.lecturer_id == models.LecturerCourse.lecturer_id)
        .outerjoin(models.Course, models.Course.course_id == models.LecturerCourse.course_id)
        .order_by(models.LecturerCourse.course_id, models.LecturerCourse.lecturer_id)
    )
    if lecturer_id:
        statement = statement.where(models.LecturerCourse.lecturer_id == lecturer_id)
    if course_id:
        statement = statement.where(models.LecturerCourse.course_id == course_id)
    return [_to_dict(*row) for row in db.execute(statement).all()]


def get_relation(db: Session, lecturer_id: str, course_id: str) -> models.LecturerCourse | None:
    return db.get(models.LecturerCourse, (lecturer_id, course_id))


def get_relation_dict(db: Session, lecturer_id: str, course_id: str) -> dict | None:
    relation = get_relation(db, lecturer_id, course_id)
    if relation is None:
        return None
    return _to_dict(relation, db.get(models.Lecturer, lecturer_id), db.get(models.Course, course_id))


def create_relation(db: Session, data: LecturerCourseCreate) -> dict:
    db.add(models.LecturerCourse(**data.model_dump()))
    db.commit()
    return get_relation_dict(db, data.lecturer_id, data.course_id)


def update_relation(db: Session, relation: models.LecturerCourse, data: LecturerCourseUpdate) -> dict:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(relation, key, value)
    db.commit()
    return get_relation_dict(db, relation.lecturer_id, relation.course_id)


def delete_relation(db: Session, relation: models.LecturerCourse) -> None:
    db.delete(relation)
    db.commit()
