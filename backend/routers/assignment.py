from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from crud import assignment as crud_assignment
from database.connection import get_db
from schemas.assignment import AssignmentBulkSave, AssignmentResponse, AssignmentUpdate, BulkSaveResult
from services import assignment_service
from services.assignment_service import AssignmentRejected

router = APIRouter(prefix="/api/assignments", tags=["Assignments"])


@router.get("/", response_model=list[AssignmentResponse])
def read_assignments(term: Optional[str] = None, lecturer_id: Optional[str] = None, db: Session = Depends(get_db)):
    return crud_assignment.list_assignments(db, term=term, lecturer_id=lecturer_id)


@router.delete("/", response_model=BulkSaveResult)
def clear_term(term: str, db: Session = Depends(get_db)):
    """Xoá toàn bộ phân công của một học kỳ (dữ liệu lớp, giảng viên giữ nguyên)."""
    removed = crud_assignment.delete_term(db, term)
    return {"term": term, "saved": 0, "replaced": removed}


@router.post("/bulk", response_model=BulkSaveResult)
def save_plan(body: AssignmentBulkSave, db: Session = Depends(get_db)):
    """Lưu phương án GA: thay toàn bộ phân công của các lớp có trong phương án."""
    pairs = [(item.class_id, item.lecturer_id) for item in body.assignments]
    try:
        replaced = assignment_service.save_plan(db, body.term, pairs)
    except AssignmentRejected as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc
    return {"term": body.term, "saved": len(pairs), "replaced": replaced}


@router.put("/{class_id}", response_model=list[AssignmentResponse])
def set_lecturer(class_id: str, body: AssignmentUpdate, db: Session = Depends(get_db)):
    """Gán (hoặc đổi) giảng viên cho một lớp, có kiểm tra năng lực và trùng lịch."""
    try:
        assignment_service.assign(db, class_id, body.lecturer_id)
    except AssignmentRejected as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc
    return [row for row in crud_assignment.list_assignments(db) if row["class_id"] == class_id]


@router.delete("/{class_id}/{lecturer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment(class_id: str, lecturer_id: str, db: Session = Depends(get_db)):
    link = crud_assignment.get_assignment(db, class_id, lecturer_id)
    if not link:
        raise HTTPException(404, "Không tìm thấy phân công")
    crud_assignment.delete_assignment(db, link)
