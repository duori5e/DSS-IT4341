from dataclasses import dataclass
from enum import IntEnum

import numpy as np
from numpy.typing import NDArray

# ============================================================
# Type aliases
# ============================================================

IntArray = NDArray[np.int16]
BoolMatrix = NDArray[np.bool_]
RoleMatrix = NDArray[np.int8]
FloatArray = NDArray[np.float32]
ClassId = int | str


class LecturerCourseRole(IntEnum):
    """Role of a lecturer in a course's professional group."""

    INELIGIBLE = 0
    MEMBER = 1
    SECRETARY = 2
    COORDINATOR = 3


# ============================================================
# Class and Session models
# ============================================================


@dataclass(frozen=True)
class Session:
    """
    Represents one scheduled session of a class.

    All time values use minutes from 00:00.
    Weeks contains the teaching weeks of this session.
    """

    session_no: int
    day: int
    start_minute: int
    end_minute: int
    weeks: frozenset[int]
    session_periods: int


@dataclass(frozen=True)
class ClassInfo:
    """
    Stores static information of one class.
    """

    class_id: ClassId
    term: int | str
    course_id: str

    notes: str | None
    class_type: str
    status: str

    registered_count: int
    max_capacity: int

    weekly_periods: int
    semester_periods: int

    class_size_coefficient: float
    teaching_load: float


@dataclass(frozen=True)
class ScheduledClass:
    """
    Combines class metadata with its scheduled sessions.
    """

    info: ClassInfo
    sessions: tuple[Session, ...]


# ============================================================
# Lecturer model
# ============================================================


@dataclass(frozen=True)
class Lecturer:
    """
    Stores lecturer information.

    Lecturer_ID is kept as a string because it is an identifier,
    not a numeric value.
    """

    lecturer_id: str
    staff_id: str

    name: str
    email: str | None
    position: str | None
    degree: str | None
    seniority: str | None


# ============================================================
# GA Problem model
# ============================================================


@dataclass
class GAProblem:
    """
    Complete input data for the Genetic Algorithm.

    External IDs:
        class_idx_to_id
        lecturer_idx_to_id

    Internal indices:
        Class index: 0 ... number_of_classes - 1
        Lecturer index: 0 ... number_of_lecturers - 1

    Chromosome representation:
        genes[i] = lecturer index assigned to class index i.
    """

    # --------------------------------------------------------
    # ID mappings
    # --------------------------------------------------------

    class_id_to_idx: dict[ClassId, int]
    class_idx_to_id: tuple[ClassId, ...]

    lecturer_id_to_idx: dict[str, int]
    lecturer_idx_to_id: tuple[str, ...]

    # --------------------------------------------------------
    # Original entities
    # --------------------------------------------------------

    classes: dict[ClassId, ScheduledClass]
    lecturers: dict[str, Lecturer]

    # --------------------------------------------------------
    # Lecturer-course eligibility and roles
    # --------------------------------------------------------

    # Class index -> eligible lecturer indices (derived from role_matrix != 0)
    candidates_by_class: list[list[int]]

    candidate_masks: tuple[int, ...]

    # Lecturer index -> eligible class indices (derived from role_matrix != 0)
    classes_by_lecturer: list[list[int]]

    # role_matrix[class_idx, lecturer_idx]:
    # 0 = ineligible, 1 = MEMBER, 2 = SECRETARY, 3 = COORDINATOR
    role_matrix: RoleMatrix

    # --------------------------------------------------------
    # Conflict graph
    # --------------------------------------------------------

    # Class index -> conflicting class indices
    conflicts_by_class: list[list[int]]

    # conflict_matrix[class_idx, other_class_idx]
    conflict_matrix: BoolMatrix

    # Class index -> bitmask of conflicting classes.
    # Bit i is 1 if this class conflicts with class i.
    conflict_masks: tuple[int, ...]

    # --------------------------------------------------------
    # Class attributes
    # --------------------------------------------------------

    # teaching_loads[class_idx]
    # Total normalized teaching workload for the entire semester.
    teaching_loads: FloatArray

    # --------------------------------------------------------
    # Fixed assignments
    # --------------------------------------------------------

    # class_idx -> lecturer_idx
    fixed_assignments: dict[int, int]

    @property
    def number_of_classes(self) -> int:
        return len(self.class_idx_to_id)

    @property
    def number_of_lecturers(self) -> int:
        return len(self.lecturer_idx_to_id)


# ============================================================
# Chromosome model
# ============================================================


@dataclass
class Chromosome:
    """
    Represents one candidate lecturer assignment.

    genes[i] is the internal lecturer index assigned
    to the class at internal index i.

    fitness is None until the chromosome is evaluated.
    """

    genes: IntArray
    fitness: float | None = None
