import pandas as pd

from preprocessing.lecturer.config import (
    VALID_ROLES,
    TEACHING_COUNT_MIN,
    LECTURER_REQUIRED_COLUMNS,
    LECTURER_COURSE_REQUIRED_COLUMNS,
    COURSE_REQUIRED_COLUMNS,
)


def validate_lecturer_data(
    data: dict[str, pd.DataFrame],
) -> dict:
    """
    Validate cleaned and deduplicated lecturer datasets.

    Duplicate lecturer IDs and conflicting lecturer-course relationships
    are errors. Duplicate course IDs are warnings because the course
    catalog is currently used for reference checking, not GA genes.
    """
    errors: list[dict] = []
    warnings: list[dict] = []

    def add_error(code: str, message: str) -> None:
        errors.append({"code": code, "message": message})

    def add_warning(code: str, message: str) -> None:
        warnings.append({"code": code, "message": message})

    expected = {
        "lecturers": LECTURER_REQUIRED_COLUMNS,
        "lecturer_courses": LECTURER_COURSE_REQUIRED_COLUMNS,
        "courses": COURSE_REQUIRED_COLUMNS,
    }

    for dataset_name, columns in expected.items():
        if dataset_name not in data:
            add_error(
                "MISSING_DATASET",
                f"Missing dataset '{dataset_name}'.",
            )
            continue

        missing_columns = [
            column for column in columns
            if column not in data[dataset_name].columns
        ]
        if missing_columns:
            add_error(
                "MISSING_COLUMNS",
                f"{dataset_name} is missing columns: {missing_columns}",
            )

    if errors:
        return {
            "is_valid": False,
            "errors": errors,
            "warnings": warnings,
            "statistics": {},
        }

    lecturers = data["lecturers"]
    relations = data["lecturer_courses"]
    courses = data["courses"]

    # Required identifiers must be present.
    for dataset_name, frame, columns in [
        ("lecturers", lecturers, ["Lecturer_ID"]),
        ("lecturer_courses", relations, ["Lecturer_ID", "Course_Id"]),
        ("courses", courses, ["Course_Id"]),
    ]:
        for column in columns:
            missing_count = int(frame[column].isna().sum())
            if missing_count:
                add_error(
                    "MISSING_IDENTIFIER",
                    f"{dataset_name}.{column} has {missing_count} missing values.",
                )

    # Lecturer_ID must identify exactly one lecturer record.
    duplicate_lecturers = lecturers[
        lecturers["Lecturer_ID"].duplicated(keep=False)
    ]
    if not duplicate_lecturers.empty:
        duplicate_details = duplicate_lecturers[
            ["Lecturer_ID", "staffID", "Lecture_name", "Email"]
        ].to_dict("records")
        add_error(
            "DUPLICATE_LECTURER_ID",
            "Lecturer_ID has multiple non-identical lecturer records: "
            f"{duplicate_details}",
        )

    # Each lecturer-course pair should be unique after exact deduplication.
    duplicate_relations = relations[
        relations.duplicated(
            subset=["Lecturer_ID", "Course_Id"],
            keep=False,
        )
    ]
    if not duplicate_relations.empty:
        pairs = (
            duplicate_relations[["Lecturer_ID", "Course_Id"]]
            .drop_duplicates()
            .to_dict("records")
        )
        add_error(
            "CONFLICTING_LECTURER_COURSE",
            f"Lecturer-course pairs have conflicting metadata: {pairs}",
        )

    # Referential integrity.
    known_lecturers = set(lecturers["Lecturer_ID"].dropna())
    known_courses = set(courses["Course_Id"].dropna())

    unknown_lecturers = sorted(
        set(relations["Lecturer_ID"].dropna()) - known_lecturers
    )
    if unknown_lecturers:
        add_error(
            "UNKNOWN_LECTURER_ID",
            f"Relationships reference unknown lecturers: {unknown_lecturers}",
        )

    unknown_courses = sorted(
        set(relations["Course_Id"].dropna()) - known_courses
    )
    if unknown_courses:
        add_error(
            "UNKNOWN_COURSE_ID",
            f"Relationships reference unknown courses: {unknown_courses}",
        )

    # Teaching_Count is historical metadata, not eligibility.
    if relations["Teaching_Count"].isna().any():
        add_error(
            "MISSING_TEACHING_COUNT",
            "Teaching_Count contains missing values.",
        )

    negative_counts = relations[
        relations["Teaching_Count"].lt(TEACHING_COUNT_MIN).fillna(False)
    ]
    if not negative_counts.empty:
        add_error(
            "NEGATIVE_TEACHING_COUNT",
            "Teaching_Count contains negative values.",
        )

    invalid_roles = sorted(
        set(relations["Role"].dropna()) - VALID_ROLES
    )
    if invalid_roles:
        add_error(
            "INVALID_ROLE",
            f"Unknown lecturer-course roles: {invalid_roles}",
        )

    # Course catalog may contain multiple variants for one course ID.
    duplicate_course_ids = (
        courses.loc[
            courses["Course_Id"].duplicated(keep=False), "Course_Id"
        ]
        .dropna()
        .unique()
        .tolist()
    )
    if duplicate_course_ids:
        add_warning(
            "DUPLICATE_COURSE_ID",
            "Course catalog contains multiple rows for course IDs: "
            f"{sorted(duplicate_course_ids)}. Rows were preserved.",
        )

    statistics = {
        "lecturers": len(lecturers),
        "lecturer_course_rows": len(relations),
        "eligible_pairs": int(
            relations[["Lecturer_ID", "Course_Id"]]
            .drop_duplicates()
            .shape[0]
        ),
        "courses": len(courses),
        "unique_lecturers": int(lecturers["Lecturer_ID"].nunique()),
        "unique_courses": int(courses["Course_Id"].nunique()),
        "total_errors": len(errors),
        "total_warnings": len(warnings),
    }

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "statistics": statistics,
    }
