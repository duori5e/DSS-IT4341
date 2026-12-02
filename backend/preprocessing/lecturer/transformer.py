import pandas as pd

from preprocessing.lecturer.config import (
    LECTURER_OUTPUT_COLUMNS,
    LECTURER_COURSE_OUTPUT_COLUMNS,
    COURSE_REQUIRED_COLUMNS,
)


def transform_lecturer_data(
    data: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """
    Build normalized output datasets and the GA eligibility relation.

    Eligibility is derived only from the existence of a
    (Lecturer_ID, Course_Id) relationship. Teaching_Count and Role do not
    add or remove eligibility.
    """
    lecturers = (
        data["lecturers"][LECTURER_OUTPUT_COLUMNS]
        .sort_values("Lecturer_ID", kind="stable")
        .reset_index(drop=True)
        .copy()
    )

    lecturer_courses = (
        data["lecturer_courses"][LECTURER_COURSE_OUTPUT_COLUMNS]
        .sort_values(
            ["Course_Id", "Lecturer_ID"],
            kind="stable",
        )
        .reset_index(drop=True)
        .copy()
    )

    eligibility = (
        lecturer_courses[["Course_Id", "Lecturer_ID"]]
        .drop_duplicates()
        .sort_values(
            ["Course_Id", "Lecturer_ID"],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    courses = (
        data["courses"][COURSE_REQUIRED_COLUMNS]
        .sort_values("Course_Id", kind="stable")
        .reset_index(drop=True)
        .copy()
    )

    return {
        "lecturers": lecturers,
        "lecturer_courses": lecturer_courses,
        "eligibility": eligibility,
        "courses": courses,
    }
