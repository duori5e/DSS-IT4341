from typing import Iterable, Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from database import models


def list_assignments(db: Session, term: Optional[str] = None, lecturer_id: Optional[str] = None) -> list[dict]:
    statement = (
        select(models.ClassLecture, models.ClassSection, models.Course, models.Lecturer)
        .join(models.ClassSection, models.ClassSection.class_id == models.ClassLecture.class_id)
        .outerjoin(models.Course, models.Course.course_id == models.ClassSection.course_id)
        .outerjoin(models.Lecturer, models.Lecturer.lecturer_id == models.ClassLecture.lecturer_id)
        .order_by(models.ClassLecture.class_id, models.ClassLecture.lecturer_id)
    )
    if term:
        statement = statement.where(models.ClassSection.term == term)
    if lecturer_id:
        statement = statement.where(models.ClassLecture.lecturer_id == lecturer_id)
    return [
        {
            "class_id": link.class_id, "lecturer_id": link.lecturer_id,
            "term": section.term, "course_id": section.course_id,
            "course_name": course.course_name if course else None,
            "lecturer_name": lecturer.lecture_name if lecturer else None,
            "day": section.day, "time": section.time, "room": section.room,
        }
        for link, section, course, lecturer in db.execute(statement).all()
    ]


def get_assignment(db: Session, class_id: str, lecturer_id: str) -> models.ClassLecture | None:
    return db.get(models.ClassLecture, (class_id, lecturer_id))


def lecturers_of_class(db: Session, class_id: str) -> list[str]:
    return list(db.scalars(select(models.ClassLecture.lecturer_id).where(models.ClassLecture.class_id == class_id)))


def classes_of_lecturer(db: Session, lecturer_id: str, term: str | None) -> list[models.ClassSection]:
    statement = (
        select(models.ClassSection)
        .join(models.ClassLecture, models.ClassLecture.class_id == models.ClassSection.class_id)
        .where(models.ClassLecture.lecturer_id == lecturer_id)
    )
    if term is not None:
        statement = statement.where(models.ClassSection.term == term)
    return list(db.scalars(statement))


def replace_class_lecturer(db: Session, class_id: str, lecturer_id: str) -> None:
    db.execute(delete(models.ClassLecture).where(models.ClassLecture.class_id == class_id))
    db.add(models.ClassLecture(class_id=class_id, lecturer_id=lecturer_id))
    db.commit()


def bulk_replace(db: Session, class_ids: Iterable[str], pairs: list[tuple[str, str]]) -> int:
    """Thay toàn bộ phân công của các lớp đã cho trong một transaction. Trả về số dòng cũ bị thay."""
    class_ids = list(class_ids)
    result = db.execute(delete(models.ClassLecture).where(models.ClassLecture.class_id.in_(class_ids)))
    db.add_all(models.ClassLecture(class_id=c, lecturer_id=l) for c, l in pairs)
    db.commit()
    return result.rowcount or 0


def delete_assignment(db: Session, link: models.ClassLecture) -> None:
    db.delete(link)
    db.commit()


def delete_term(db: Session, term: str) -> int:
    class_ids = select(models.ClassSection.class_id).where(models.ClassSection.term == term)
    result = db.execute(delete(models.ClassLecture).where(models.ClassLecture.class_id.in_(class_ids)))
    db.commit()
    return result.rowcount or 0
