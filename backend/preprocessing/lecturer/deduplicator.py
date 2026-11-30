import pandas as pd

from preprocessing.lecturer.config import OBSOLETE_LECTURER_RECORDS


def _remove_exact_duplicates(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    """Remove rows identical across all columns; preserve conflicting rows."""
    before = len(df)
    result = df.drop_duplicates(keep="first").reset_index(drop=True)
    return result, before - len(result)


def deduplicate_lecturer_data(
    data: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], dict[str, int]]:
    """
    Remove only fully identical records.

    Records sharing an identifier but containing different metadata are
    intentionally preserved for validator.py to report.
    """
    lecturers, lecturer_rows_removed = _remove_exact_duplicates(
        data["lecturers"]
    )

    # Remove only records explicitly confirmed as obsolete. Matching both
    # the normalized Lecturer_ID and old email avoids broad ID-based deletion.
    obsolete_mask = pd.Series(False, index=lecturers.index)
    for lecturer_id, email in OBSOLETE_LECTURER_RECORDS:
        obsolete_mask |= (
            lecturers["Lecturer_ID"].eq(lecturer_id)
            & lecturers["Email"].str.lower().eq(email.lower())
        )

    obsolete_lecturer_rows_removed = int(obsolete_mask.sum())
    lecturers = lecturers.loc[~obsolete_mask].reset_index(drop=True)
    lecturer_courses, relationship_rows_removed = _remove_exact_duplicates(
        data["lecturer_courses"]
    )
    courses, course_rows_removed = _remove_exact_duplicates(data["courses"])

    return (
        {
            "lecturers": lecturers,
            "lecturer_courses": lecturer_courses,
            "courses": courses,
        },
        {
            "lecturer_rows_removed": lecturer_rows_removed,
            "obsolete_lecturer_rows_removed": obsolete_lecturer_rows_removed,
            "lecturer_course_rows_removed": relationship_rows_removed,
            "course_rows_removed": course_rows_removed,
        },
    )
