from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from schemas.classes import ClassSessionData


class EligibleLecturer(BaseModel):
    lecturer_id: str
    teaching_count: int
    role: str | None = None


class ClassInputDSS(BaseModel):
    class_id: str
    term: str | None = None
    course_id: str | None = None
    day: str | None = None
    time: str | None = None
    period: str | None = None
    room: str | None = None
    sessions: list[ClassSessionData] = Field(default_factory=list)
    eligible_lecturers: list[EligibleLecturer] = Field(default_factory=list)


class ScenarioInputResponse(BaseModel):
    scenario_name: str
    total_classes: int
    data: list[ClassInputDSS]


class DSSRunRequest(BaseModel):
    term: str = Field(min_length=1)
    fixed_assignments: dict[str, str] = Field(default_factory=dict)
    population_size: int = Field(default=20, ge=3, le=100)
    max_generations: int = Field(default=20, ge=0, le=200)
    random_seed: int | None = Field(default=42, ge=0)


class DSSAssignment(BaseModel):
    class_id: str
    course_id: str
    lecturer_id: str
    lecturer_name: str
    teaching_load: float
    role: str
    is_fixed: bool


class DSSRunResult(BaseModel):
    best_fitness: float
    generations_run: int
    stop_reason: str
    role_suitability: float
    load_balance: float
    assignments: list[DSSAssignment]


class DSSRunResponse(BaseModel):
    run_id: UUID
    term: str
    status: Literal["queued", "running", "completed", "failed"]
    result: DSSRunResult | None = None
    error: str | None = None
