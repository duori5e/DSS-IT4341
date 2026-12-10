from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

# Khớp với ga.models.LecturerCourseRole (bỏ INELIGIBLE: không đủ điều kiện thì xoá quan hệ).
Role = Literal["MEMBER", "SECRETARY", "COORDINATOR"]


class LecturerCourseCreate(BaseModel):
    lecturer_id: str = Field(min_length=1)
    course_id: str = Field(min_length=1)
    teaching_count: int = Field(default=0, ge=0)
    role: Role = "MEMBER"


class LecturerCourseUpdate(BaseModel):
    teaching_count: Optional[int] = Field(default=None, ge=0)
    role: Optional[Role] = None


class LecturerCourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lecturer_id: str
    course_id: str
    teaching_count: int | None = 0
    role: str | None = None
    lecturer_name: str | None = None
    course_name: str | None = None
