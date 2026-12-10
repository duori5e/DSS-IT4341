from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from crud import course as crud_course, lecturer as crud_lecturer, lecturer_course as crud_lc
from database.connection import get_db
from schemas.lecturer_course import LecturerCourseCreate, LecturerCourseResponse, LecturerCourseUpdate

router = APIRouter(prefix="/api/lecturer-courses", tags=["Lecturer Courses"])


@router.get("/", response_model=list[LecturerCourseResponse])
def read_relations(lecturer_id: Optional[str] = None, course_id: Optional[str] = None, db: Session = Depends(get_db)):
    return crud_lc.list_relations(db, lecturer_id=lecturer_id, course_id=course_id)


@router.post("/", response_model=LecturerCourseResponse, status_code=status.HTTP_201_CREATED)
def create_relation(data: LecturerCourseCreate, db: Session = Depends(get_db)):
    if not crud_lecturer.get_lecturer(db, data.lecturer_id):
        raise HTTPException(404, f"Không tìm thấy giảng viên '{data.lecturer_id}'")
    if not crud_course.get_course(db, data.course_id):
        raise HTTPException(404, f"Không tìm thấy học phần '{data.course_id}'")
    if crud_lc.get_relation(db, data.lecturer_id, data.course_id):
        raise HTTPException(400, f"Giảng viên {data.lecturer_id} đã được gán môn {data.course_id}")
    return crud_lc.create_relation(db, data)


@router.put("/{lecturer_id}/{course_id}", response_model=LecturerCourseResponse)
def update_relation(lecturer_id: str, course_id: str, data: LecturerCourseUpdate, db: Session = Depends(get_db)):
    relation = crud_lc.get_relation(db, lecturer_id, course_id)
    if not relation:
        raise HTTPException(404, "Không tìm thấy quan hệ giảng viên – môn")
    return crud_lc.update_relation(db, relation, data)


@router.delete("/{lecturer_id}/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_relation(lecturer_id: str, course_id: str, db: Session = Depends(get_db)):
    relation = crud_lc.get_relation(db, lecturer_id, course_id)
    if not relation:
        raise HTTPException(404, "Không tìm thấy quan hệ giảng viên – môn")
    crud_lc.delete_relation(db, relation)
