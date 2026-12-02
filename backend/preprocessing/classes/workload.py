import pandas as pd

from preprocessing.classes.config import (
    TIME_SLOT_PERIODS,
    CLASS_SIZE_COEFFICIENTS,
)


def map_session_periods(df: pd.DataFrame) -> pd.DataFrame:
    """
    Map each session's Time into its actual teaching periods.

    Adds:
        Session_Periods
    """
    if "Time" not in df.columns:
        raise ValueError("Missing required column: Time")

    result = df.copy()

    result["Time"] = result["Time"].astype("string").str.strip()

    # Find time slots without a mapping
    actual_slots = set(result["Time"].dropna().unique())
    unmapped_slots = actual_slots - set(TIME_SLOT_PERIODS)

    if unmapped_slots:
        raise ValueError(f"Unmapped time slots: {sorted(unmapped_slots)}")

    if result["Time"].isna().any():
        raise ValueError("Missing Time values found.")

    result["Session_Periods"] = result["Time"].map(TIME_SLOT_PERIODS).astype("Int64")

    return result


def get_class_size_coefficient(max_students: int) -> float:
    """Get workload coefficient based on maximum class size."""
    if pd.isna(max_students):
        raise ValueError("Max cannot be missing.")

    if (
        not isinstance(max_students, (int, float))
        or isinstance(max_students, bool)
        or not float(max_students).is_integer()
        or max_students <= 0
    ):
        raise ValueError(f"Max must be a positive integer, got {max_students!r}")

    for upper_bound, coefficient in CLASS_SIZE_COEFFICIENTS:
        if max_students <= upper_bound:
            return coefficient

    raise ValueError(f"Invalid Max value: {max_students}")


def calculate_class_workload(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate total teaching workload for each class over the semester.

    Required columns:
        Class_Id, Max, Session_Periods, Weeks_List

    Returns one row per Class_Id with:
        Class_Id
        Max
        Weekly_Periods
        Semester_Periods
        Class_Size_Coefficient
        Teaching_Load
    """
    required_columns = [
        "Class_Id",
        "Max",
        "Session_Periods",
        "Weeks_List",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    if df.empty:
        raise ValueError("Cannot calculate workload from empty data.")

    if df[required_columns].isna().any().any():
        raise ValueError("Missing values found in workload input columns.")

    # Validate week lists and calculate the number of teaching weeks per session.
    for index, weeks in df["Weeks_List"].items():
        if not isinstance(weeks, list) or not weeks:
            raise ValueError(
                f"Invalid Weeks_List at row {index}: expected a non-empty list."
            )

        if any(
            not isinstance(week, int) or isinstance(week, bool) or week < 1
            for week in weeks
        ):
            raise ValueError(f"Invalid week numbers at row {index}: {weeks!r}")

        if len(weeks) != len(set(weeks)):
            raise ValueError(f"Duplicate weeks at row {index}: {weeks!r}")

    # Max must be consistent across sessions of the same class.
    max_counts = df.groupby("Class_Id")["Max"].nunique()
    inconsistent_classes = max_counts[max_counts > 1].index.tolist()

    if inconsistent_classes:
        raise ValueError(f"Inconsistent Max values for classes: {inconsistent_classes}")

    # Calculate total periods for each session over the semester.
    session_data = df.copy()
    session_data["_Semester_Periods"] = (
        session_data["Session_Periods"] * session_data["Weeks_List"].str.len()
    )

    # Aggregate at class level.
    class_workload = session_data.groupby(
        "Class_Id",
        as_index=False,
    ).agg(
        Max=("Max", "first"),
        Weekly_Periods=("Session_Periods", "sum"),
        Semester_Periods=("_Semester_Periods", "sum"),
    )

    class_workload["Class_Size_Coefficient"] = class_workload["Max"].apply(
        get_class_size_coefficient
    )

    class_workload["Teaching_Load"] = (
        class_workload["Semester_Periods"] * class_workload["Class_Size_Coefficient"]
    )

    return class_workload
