from pydantic import BaseModel, Field


class AssignmentItem(BaseModel):
    class_id: str = Field(min_length=1)
    lecturer_id: str = Field(min_length=1)


class AssignmentBulkSave(BaseModel):
    term: str = Field(min_length=1)
    assignments: list[AssignmentItem] = Field(min_length=1)


class AssignmentUpdate(BaseModel):
    lecturer_id: str = Field(min_length=1)


class AssignmentResponse(BaseModel):
    class_id: str
    lecturer_id: str
    term: str | None = None
    course_id: str | None = None
    course_name: str | None = None
    lecturer_name: str | None = None
    day: str | None = None
    time: str | None = None
    room: str | None = None


class BulkSaveResult(BaseModel):
    term: str
    saved: int
    replaced: int
