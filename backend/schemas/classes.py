from typing import Annotated, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator


class ClassSessionData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_no: int = Field(ge=1)
    day: int = Field(ge=2, le=8)
    start_minute: int = Field(ge=0, lt=1440)
    end_minute: int = Field(gt=0, le=1440)
    weeks: list[Annotated[int, Field(ge=1)]] = Field(min_length=1)
    session_periods: int = Field(ge=1)
    period: str | None = None
    room: str | None = None

    @model_validator(mode="after")
    def validate_timetable(self):
        if self.start_minute >= self.end_minute:
            raise ValueError("end_minute must be greater than start_minute")
        if len(self.weeks) != len(set(self.weeks)):
            raise ValueError("weeks must contain unique week numbers")
        return self


def unique_session_numbers(sessions: list[ClassSessionData]) -> list[ClassSessionData]:
    if len(sessions) != len({session.session_no for session in sessions}):
        raise ValueError("session_no must be unique within a class")
    return sessions


ClassSessions = Annotated[list[ClassSessionData], AfterValidator(unique_session_numbers)]

class ClassBase(BaseModel):
    class_id: str
    term: Optional[str] = None
    course_id: Optional[str] = None
    notes: Optional[str] = None
    session_no: Optional[int] = None
    day: Optional[str] = None
    time: Optional[str] = None
    period: Optional[str] = Field(default=None, coerce_numbers_to_str=True)
    weeks: Optional[str] = None
    room: Optional[str] = None
    requires_lab: Optional[str] = None
    registered_count: Optional[int] = 0
    max_capacity: Optional[int] = 0
    status: Optional[str] = None
    class_type: Optional[str] = None
    management_code: Optional[str] = None
    sessions: ClassSessions = Field(default_factory=list)

class ClassCreate(ClassBase):
    pass

class ClassResponse(ClassBase):
    model_config = ConfigDict(from_attributes=True)

class ClassUpdate(BaseModel):
    term: Optional[str] = None
    course_id: Optional[str] = None
    notes: Optional[str] = None
    session_no: Optional[int] = None
    day: Optional[str] = None
    time: Optional[str] = None
    period: Optional[str] = Field(default=None, coerce_numbers_to_str=True)
    weeks: Optional[str] = None
    room: Optional[str] = None
    requires_lab: Optional[str] = None
    registered_count: Optional[int] = None
    max_capacity: Optional[int] = None
    status: Optional[str] = None
    class_type: Optional[str] = None
    management_code: Optional[str] = None
    sessions: ClassSessions = Field(default_factory=list)
