import pandas as pd

from preprocessing.lecturer.config import (
    LECTURER_ID_PREFIX,
    ROLE_MAP,
    LECTURER_REQUIRED_COLUMNS,
    LECTURER_COURSE_REQUIRED_COLUMNS,
    COURSE_REQUIRED_COLUMNS,
)


def _normalize_string_column(series: pd.Series) -> pd.Series:
    """Normalize text while preserving missing values."""
    return (
        series.astype("string")
        .str.replace(r"\\s+", " ", regex=True)
        .str.strip()
        .replace("", pd.NA)
    )


def _normalize_lecturer_id(series: pd.Series) -> pd.Series:
    """Remove whitespace and the optional leading '#' from lecturer IDs."""
    values = _normalize_string_column(series)
    if LECTURER_ID_PREFIX:
        values = values.str.removeprefix(LECTURER_ID_PREFIX)
    return values


def _normalize_course_id(series: pd.Series) -> pd.Series:
    """Normalize course IDs to uppercase."""
    return _normalize_string_column(series).str.upper()


def _normalize_integer_column(
    series: pd.Series,
    column_name: str,
) -> pd.Series:
    """Convert a numeric column to nullable Int64; reject fractions/text."""
    numeric = pd.to_numeric(series, errors="raise")
    non_null = numeric.dropna()

    if not non_null.mod(1).eq(0).all():
        raise ValueError(
            f"Column '{column_name}' contains non-integer values."
        )

    return numeric.astype("Int64")


def clean_lecturers(df: pd.DataFrame) -> pd.DataFrame:
    """Clean lecturer metadata without removing or merging records."""
    missing = [
        column for column in LECTURER_REQUIRED_COLUMNS
        if column not in df.columns
    ]
    if missing:
        raise ValueError(f"Lecturer dataset is missing columns: {missing}")

    cleaned = df[LECTURER_REQUIRED_COLUMNS].copy()
    cleaned["Lecturer_ID"] = _normalize_lecturer_id(cleaned["Lecturer_ID"])

    # staffID is an identifier, not a quantity; keep it as text.
    for column in [
        "staffID", "Lecture_name", "Email", "Position", "Degree", "Seniority"
    ]:
        cleaned[column] = _normalize_string_column(cleaned[column])

    return cleaned


def clean_lecturer_courses(df: pd.DataFrame) -> pd.DataFrame:
    """Clean lecturer-course relationships and normalize role labels."""
    missing = [
        column for column in LECTURER_COURSE_REQUIRED_COLUMNS
        if column not in df.columns
    ]
    if missing:
        raise ValueError(
            f"Lecturer-course dataset is missing columns: {missing}"
        )

    cleaned = df[LECTURER_COURSE_REQUIRED_COLUMNS].copy()
    cleaned["Lecturer_ID"] = _normalize_lecturer_id(
        cleaned["Lecturer_ID"]
    )
    cleaned["Course_Id"] = _normalize_course_id(cleaned["Course_Id"])
    cleaned["Teaching_Count"] = _normalize_integer_column(
        cleaned["Teaching_Count"], "Teaching_Count"
    )

    roles = _normalize_string_column(cleaned["Role"]).str.upper()
    cleaned["Role"] = roles.map(ROLE_MAP).fillna(roles).fillna("MEMBER")
    cleaned["Role"] = cleaned["Role"].astype("string")

    return cleaned


def clean_courses(df: pd.DataFrame) -> pd.DataFrame:
    """Clean course catalog fields while preserving duplicate course rows."""
    missing = [
        column for column in COURSE_REQUIRED_COLUMNS
        if column not in df.columns
    ]
    if missing:
        raise ValueError(f"Course dataset is missing columns: {missing}")

    cleaned = df[COURSE_REQUIRED_COLUMNS].copy()
    cleaned["Course_Id"] = _normalize_course_id(cleaned["Course_Id"])

    for column in ["Course_name", "Weight"]:
        cleaned[column] = _normalize_string_column(cleaned[column])

    for column in ["LT+BT", "BT", "TN"]:
        cleaned[column] = _normalize_integer_column(cleaned[column], column)

    return cleaned


def clean_lecturer_data(
    data: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """Clean the three lecturer-related source datasets."""
    return {
        "lecturers": clean_lecturers(data["lecturers"]),
        "lecturer_courses": clean_lecturer_courses(
            data["lecturer_courses"]
        ),
        "courses": clean_courses(data["courses"]),
    }
