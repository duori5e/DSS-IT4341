"""Ràng buộc nghiệp vụ khi người dùng tự sửa phân công (ngoài GA)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from crud import assignment as crud_assignment
from database import models


class AssignmentRejected(ValueError):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.status_code = status_code


def _sessions_overlap(a: models.ClassSession, b: models.ClassSession) -> bool:
    return (
        a.day == b.day
        and a.start_minute < b.end_minute
        and b.start_minute < a.end_minute
        and bool(set(a.weeks) & set(b.weeks))
    )


def check_eligible(db: Session, section: models.ClassSection, lecturer_id: str) -> None:
    if db.get(models.Lecturer, lecturer_id) is None:
        raise AssignmentRejected(f"Không tìm thấy giảng viên '{lecturer_id}'", 404)
    relation = db.get(models.LecturerCourse, (lecturer_id, section.course_id))
    if relation is None or (relation.role or "").upper() == "INELIGIBLE":
        raise AssignmentRejected(
            f"Giảng viên {lecturer_id} chưa được gán dạy môn {section.course_id}. "
            "Thêm quan hệ giảng viên – môn trước."
        )


def check_no_conflict(db: Session, section: models.ClassSection, lecturer_id: str) -> None:
    for other in crud_assignment.classes_of_lecturer(db, lecturer_id, section.term):
        if other.class_id == section.class_id:
            continue
        for mine in section.sessions:
            for theirs in other.sessions:
                if _sessions_overlap(mine, theirs):
                    raise AssignmentRejected(
                        f"Giảng viên {lecturer_id} bị trùng lịch với lớp {other.class_id} "
                        f"(thứ {mine.day}, cùng khung giờ và có tuần trùng nhau).",
                        409,
                    )


def assign(db: Session, class_id: str, lecturer_id: str) -> None:
    section = db.get(models.ClassSection, class_id)
    if section is None:
        raise AssignmentRejected(f"Không tìm thấy lớp học phần '{class_id}'", 404)
    check_eligible(db, section, lecturer_id)
    check_no_conflict(db, section, lecturer_id)
    crud_assignment.replace_class_lecturer(db, class_id, lecturer_id)


def save_plan(db: Session, term: str, pairs: list[tuple[str, str]]) -> int:
    class_ids = [c for c, _ in pairs]
    if len(class_ids) != len(set(class_ids)):
        raise AssignmentRejected("Mỗi lớp chỉ được có một giảng viên trong phương án")
    found = set(db.scalars(
        select(models.ClassSection.class_id)
        .where(models.ClassSection.class_id.in_(class_ids), models.ClassSection.term == term)
    ))
    missing = [c for c in class_ids if c not in found]
    if missing:
        raise AssignmentRejected(f"Các lớp không thuộc kỳ {term}: {', '.join(missing[:10])}")
    lecturer_ids = {l for _, l in pairs}
    known = set(db.scalars(select(models.Lecturer.lecturer_id).where(models.Lecturer.lecturer_id.in_(lecturer_ids))))
    unknown = sorted(lecturer_ids - known)
    if unknown:
        raise AssignmentRejected(f"Không tìm thấy giảng viên: {', '.join(unknown[:10])}")
    return crud_assignment.bulk_replace(db, class_ids, pairs)
