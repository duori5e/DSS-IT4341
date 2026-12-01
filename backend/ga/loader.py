import ast
import csv
import json
import math

from pathlib import Path

from ga.models import (
    ClassInfo,
    Lecturer,
    LecturerCourseRole,
    ScheduledClass,
    Session,
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read a CSV file and return its rows as dictionaries."""
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError(f"CSV file has no header: {path}")

        return [
            {
                key: value if value is not None else ""
                for key, value in row.items()
                if key is not None
            }
            for row in reader
        ]


def _required(row: dict[str, str], column: str) -> str:
    """Get a required, non-empty CSV field."""
    value = row.get(column, "").strip()

    if not value:
        raise ValueError(f"Required column '{column}' is empty")

    return value


def _optional(row: dict[str, str], column: str) -> str | None:
    """Get an optional CSV field."""
    value = row.get(column, "").strip()
    return value if value else None


def _parse_weeks(value: str) -> frozenset[int]:
    """
    Parse Weeks_List into a set of week numbers.

    Supported formats:
    - JSON/Python list: "[1, 2, 3]"
    - Comma-separated: "1,2,3"
    - Semicolon-separated: "1;2;3"
    - Pipe-separated: "1|2|3"
    """
    value = value.strip()

    if not value:
        raise ValueError("Weeks_List cannot be empty")

    if value.startswith("[") and value.endswith("]"):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            parsed = ast.literal_eval(value)

        if not isinstance(parsed, list):
            raise ValueError(f"Invalid Weeks_List: {value}")

        weeks = [int(week) for week in parsed]
    else:
        normalized = value.replace(";", ",").replace("|", ",")
        weeks = [int(part.strip()) for part in normalized.split(",") if part.strip()]

    if not weeks:
        raise ValueError(f"Weeks_List contains no weeks: {value}")

    if any(week <= 0 for week in weeks):
        raise ValueError(f"Invalid week number in Weeks_List: {value}")

    return frozenset(weeks)


def load_classes(
    classes_path: Path,
    sessions_path: Path,
) -> dict[int, ScheduledClass]:
    """Load classes and attach their timetable sessions."""

    class_rows = _read_csv(classes_path)
    session_rows = _read_csv(sessions_path)

    sessions_by_class: dict[int, list[Session]] = {}

    for row in session_rows:
        class_id = int(_required(row, "Class_Id"))

        session = Session(
            session_no=int(_required(row, "Session_No")),
            day=int(_required(row, "Day")),
            start_minute=int(_required(row, "Start_Minute")),
            end_minute=int(_required(row, "End_Minute")),
            weeks=_parse_weeks(_required(row, "Weeks_List")),
            session_periods=int(_required(row, "Session_Periods")),
        )

        if session.start_minute >= session.end_minute:
            raise ValueError(
                f"Invalid time range in class {class_id}, "
                f"session {session.session_no}"
            )

        sessions_by_class.setdefault(class_id, []).append(session)

    classes: dict[int, ScheduledClass] = {}

    for row in class_rows:
        class_id = int(_required(row, "Class_Id"))

        if class_id in classes:
            raise ValueError(f"Duplicate Class_Id: {class_id}")

        info = ClassInfo(
            class_id=class_id,
            term=int(_required(row, "Term")),
            course_id=_required(row, "Course_Id"),
            notes=_optional(row, "Notes"),
            class_type=_required(row, "Class_Type"),
            status=_required(row, "Status"),
            registered_count=int(_required(row, "Registered_Count")),
            max_capacity=int(_required(row, "Max")),
            weekly_periods=int(_required(row, "Weekly_Periods")),
            semester_periods=int(_required(row, "Semester_Periods")),
            class_size_coefficient=float(_required(row, "Class_Size_Coefficient")),
            teaching_load=float(_required(row, "Teaching_Load")),
        )

        class_sessions = sessions_by_class.pop(class_id, [])
        class_sessions.sort(key=lambda session: session.session_no)

        if not class_sessions:
            raise ValueError(f"Class {class_id} has no timetable sessions")

        # Validate aggregated workload against session data.
        calculated_weekly_periods = sum(
            session.session_periods for session in class_sessions
        )

        calculated_semester_periods = sum(
            session.session_periods * len(session.weeks) for session in class_sessions
        )

        if info.weekly_periods != calculated_weekly_periods:
            raise ValueError(
                f"Weekly_Periods mismatch for class {class_id}: "
                f"CSV={info.weekly_periods}, "
                f"calculated={calculated_weekly_periods}"
            )

        if info.semester_periods != calculated_semester_periods:
            raise ValueError(
                f"Semester_Periods mismatch for class {class_id}: "
                f"CSV={info.semester_periods}, "
                f"calculated={calculated_semester_periods}"
            )

        expected_teaching_load = info.semester_periods * info.class_size_coefficient

        if not math.isclose(
            info.teaching_load,
            expected_teaching_load,
            rel_tol=1e-6,
            abs_tol=1e-6,
        ):
            raise ValueError(
                f"Teaching_Load mismatch for class {class_id}: "
                f"CSV={info.teaching_load}, "
                f"calculated={expected_teaching_load}"
            )

        classes[class_id] = ScheduledClass(
            info=info,
            sessions=tuple(class_sessions),
        )

    # Sessions must not reference an unknown class.
    if sessions_by_class:
        unknown_ids = sorted(sessions_by_class.keys())
        raise ValueError(f"Sessions reference unknown Class_Id values: {unknown_ids}")

    return classes


def load_course_ids(courses_path: Path) -> set[str]:
    """Load all valid Course_Id values from courses.csv."""
    rows = _read_csv(courses_path)

    course_ids = {_required(row, "Course_Id") for row in rows}

    return course_ids


def load_lecturers(lecturers_path: Path) -> dict[str, Lecturer]:
    """Load lecturers, keyed by their external Lecturer_ID."""

    rows = _read_csv(lecturers_path)
    lecturers: dict[str, Lecturer] = {}

    for row in rows:
        lecturer_id = _required(row, "Lecturer_ID")

        if lecturer_id in lecturers:
            raise ValueError(f"Duplicate Lecturer_ID: {lecturer_id}")

        lecturer = Lecturer(
            lecturer_id=lecturer_id,
            staff_id=_required(row, "staffID"),
            name=_required(row, "Lecture_name"),
            email=_optional(row, "Email"),
            position=_optional(row, "Position"),
            degree=_optional(row, "Degree"),
            seniority=_optional(row, "Seniority"),
        )

        lecturers[lecturer_id] = lecturer

    return lecturers


def load_lecturer_course_roles(
    lecturer_courses_path: Path,
) -> dict[tuple[str, str], LecturerCourseRole]:
    """
    Load lecturer-course relationships and their professional-group roles.

    The returned mapping is keyed by (Course_Id, Lecturer_ID).
    Teaching_Count is intentionally ignored.
    """
    rows = _read_csv(lecturer_courses_path)

    role_by_course_lecturer: dict[
        tuple[str, str], LecturerCourseRole
    ] = {}

    role_mapping = {
        "MEMBER": LecturerCourseRole.MEMBER,
        "SECRETARY": LecturerCourseRole.SECRETARY,
        "COORDINATOR": LecturerCourseRole.COORDINATOR,
    }

    for row in rows:
        course_id = _required(row, "Course_Id")
        lecturer_id = _required(row, "Lecturer_ID")
        role_value = _required(row, "Role").upper()

        if role_value not in role_mapping:
            raise ValueError(
                f"Invalid Role '{role_value}' for "
                f"Course_Id={course_id}, Lecturer_ID={lecturer_id}"
            )

        key = (course_id, lecturer_id)

        if key in role_by_course_lecturer:
            raise ValueError(
                "Duplicate lecturer-course relationship: "
                f"Course_Id={course_id}, Lecturer_ID={lecturer_id}"
            )

        role_by_course_lecturer[key] = role_mapping[role_value]

    return role_by_course_lecturer


def load_data(
    data_dir: Path,
) -> tuple[
    dict[int, ScheduledClass],
    dict[str, Lecturer],
    dict[tuple[str, str], LecturerCourseRole],
]:
    classes = load_classes(
        classes_path=data_dir / "classes.csv",
        sessions_path=data_dir / "sessions.csv",
    )

    lecturers = load_lecturers(data_dir / "lecturers.csv")

    lecturer_course_roles = load_lecturer_course_roles(
        data_dir / "lecturer_courses.csv"
    )

    course_ids = load_course_ids(data_dir / "courses.csv")

    # Validate references between datasets.
    for class_id, scheduled_class in classes.items():
        course_id = scheduled_class.info.course_id

        if course_id not in course_ids:
            raise ValueError(
                f"Class {class_id} references unknown Course_Id: {course_id}"
            )

    for course_id, lecturer_id in lecturer_course_roles:
        if course_id not in course_ids:
            raise ValueError(f"Eligibility references unknown Course_Id: {course_id}")

        if lecturer_id not in lecturers:
            raise ValueError(
                f"Eligibility references unknown Lecturer_ID: {lecturer_id}"
            )

    return classes, lecturers, lecturer_course_roles
