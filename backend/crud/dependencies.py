"""Kiểm tra dữ liệu phụ thuộc trước khi xoá.

DB khai báo ON DELETE CASCADE, nên nếu xoá thẳng sẽ mất dây chuyền dữ liệu liên quan.
API chọn chặn xoá và báo rõ còn bao nhiêu bản ghi phụ thuộc, để người dùng tự xử lý trước.
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import models


def _count(db: Session, column, value) -> int:
    return db.scalar(select(func.count()).where(column == value)) or 0


def lecturer_blockers(db: Session, lecturer_id: str) -> list[str]:
    reasons = []
    if n := _count(db, models.LecturerCourse.lecturer_id, lecturer_id):
        reasons.append(f"{n} môn có thể dạy")
    if n := _count(db, models.ClassLecture.lecturer_id, lecturer_id):
        reasons.append(f"{n} lớp đã phân công")
    return reasons


def course_blockers(db: Session, course_id: str) -> list[str]:
    reasons = []
    if n := _count(db, models.ClassSection.course_id, course_id):
        reasons.append(f"{n} lớp học phần")
    if n := _count(db, models.LecturerCourse.course_id, course_id):
        reasons.append(f"{n} giảng viên có thể dạy")
    return reasons


def class_blockers(db: Session, class_id: str) -> list[str]:
    if n := _count(db, models.ClassLecture.class_id, class_id):
        return [f"{n} phân công giảng viên"]
    return []


def blocked_message(entity: str, reasons: list[str]) -> str:
    return f"Không thể xoá {entity} vì còn {', '.join(reasons)}. Hãy xoá hoặc chuyển các dữ liệu này trước."
