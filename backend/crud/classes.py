from typing import Optional
from sqlalchemy.orm import Session
from database import models
from schemas.classes import ClassCreate, ClassSessionData, ClassUpdate


TIMETABLE_FIELDS = ("session_no", "day", "time", "period", "weeks", "room")


def replace_class_sessions(db_class: models.ClassSection, sessions: list[ClassSessionData]) -> None:
    existing = {session.session_no: session for session in db_class.sessions}
    records = []
    for session in sorted(sessions, key=lambda record: record.session_no):
        record = existing.get(session.session_no)
        if record is None:
            record = models.ClassSession(session_no=session.session_no)
        for field, value in session.model_dump(exclude={"session_no"}).items():
            setattr(record, field, value)
        records.append(record)
    db_class.sessions = records

    if not sessions:
        for field in TIMETABLE_FIELDS:
            setattr(db_class, field, None)
        return

    first = records[0]
    start = f"{first.start_minute // 60:02d}{first.start_minute % 60:02d}"
    end = f"{first.end_minute // 60:02d}{first.end_minute % 60:02d}"
    db_class.session_no = first.session_no
    db_class.day = str(first.day)
    db_class.time = f"{start}-{end}"
    db_class.period = first.period
    db_class.weeks = ",".join(map(str, sorted(first.weeks)))
    db_class.room = first.room

def get_classes(
    db: Session,
    term: Optional[str] = None,
    course_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
):
    query = db.query(models.ClassSection)
    if term:
        query = query.filter(models.ClassSection.term == term)
    if course_id:
        query = query.filter(models.ClassSection.course_id == course_id)
    return query.order_by(models.ClassSection.class_id).offset(skip).limit(limit).all()

def get_class(db: Session, class_id: str, *, for_update: bool = False):
    query = db.query(models.ClassSection).filter(models.ClassSection.class_id == class_id)
    if for_update:
        query = query.with_for_update()
    return query.first()

def create_class(db: Session, class_in: ClassCreate):
    db_class = models.ClassSection(**class_in.model_dump(exclude={"sessions"}))
    if class_in.sessions:
        replace_class_sessions(db_class, class_in.sessions)
    db.add(db_class)
    db.commit()
    db.refresh(db_class)
    return db_class

def update_class(db: Session, db_class: models.ClassSection, class_update: ClassUpdate):
    update_data = class_update.model_dump(exclude_unset=True, exclude={"sessions"})
    replaces_sessions = "sessions" in class_update.model_fields_set
    if db_class.sessions and not replaces_sessions and any(
        field in update_data and update_data[field] != getattr(db_class, field)
        for field in TIMETABLE_FIELDS
    ):
        raise ValueError("Gửi trường sessions để cập nhật lịch của lớp này")
    for key, value in update_data.items():
        setattr(db_class, key, value)
    if replaces_sessions:
        replace_class_sessions(db_class, class_update.sessions)
    db.commit()
    db.refresh(db_class)
    return db_class

def delete_class(db: Session, db_class: models.ClassSection):
    db.delete(db_class)
    db.commit()
