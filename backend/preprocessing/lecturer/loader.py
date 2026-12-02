import pandas as pd

from preprocessing.lecturer.config import (
    LECTURER_FILE,
    LECTURER_COURSE_FILE,
    COURSE_FILE,
    SHEET_NAME,
    LECTURER_REQUIRED_COLUMNS,
    LECTURER_COURSE_REQUIRED_COLUMNS,
    COURSE_REQUIRED_COLUMNS,
)


def _load_excel(
    file_path,
    required_columns: list[str],
    dataset_name: str,
) -> pd.DataFrame:
    """Load an Excel file and validate its required columns."""

    if not file_path.exists():
        raise FileNotFoundError(f"{dataset_name} file not found: {file_path}")

    try:
        df = pd.read_excel(file_path, sheet_name=SHEET_NAME)
    except Exception as exc:
        raise RuntimeError(
            f"Failed to load {dataset_name} from {file_path}: {exc}"
        ) from exc

    missing_columns = [
        column for column in required_columns if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{dataset_name} is missing required columns: " f"{missing_columns}"
        )

    # Keep only the columns required by the preprocessing pipeline.
    df = df[required_columns].copy()

    return df


def load_lecturer_data() -> dict[str, pd.DataFrame]:
    """Load all lecturer-related source datasets."""

    lecturers = _load_excel(
        file_path=LECTURER_FILE,
        required_columns=LECTURER_REQUIRED_COLUMNS,
        dataset_name="Lecturer",
    )

    lecturer_courses = _load_excel(
        file_path=LECTURER_COURSE_FILE,
        required_columns=LECTURER_COURSE_REQUIRED_COLUMNS,
        dataset_name="Lecturer-Course",
    )

    courses = _load_excel(
        file_path=COURSE_FILE,
        required_columns=COURSE_REQUIRED_COLUMNS,
        dataset_name="Course",
    )

    return {
        "lecturers": lecturers,
        "lecturer_courses": lecturer_courses,
        "courses": courses,
    }
