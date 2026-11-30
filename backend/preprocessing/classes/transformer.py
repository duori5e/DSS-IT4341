import pandas as pd

from preprocessing.classes.config import DAY_MAP
from preprocessing.classes.workload import (
    map_session_periods,
    calculate_class_workload,
)

# =========================================================
# Output schemas
# =========================================================

CLASS_METADATA_COLUMNS = [
    "Class_Id",
    "Term",
    "Course_Id",
    "Notes",
    "Class_Type",
    "Status",
    "Registered_Count",
    "Max",
]

SESSION_COLUMNS = [
    "Class_Id",
    "Session_No",
    "Day",
    "Day_Name",
    "Time",
    "Start_Minute",
    "End_Minute",
    "Period",
    "Weeks",
    "Weeks_List",
    "Room",
    "Session_Periods",
]


# =========================================================
# Internal helpers
# =========================================================


def _validate_input_columns(df: pd.DataFrame) -> None:
    """Check columns required by the transformer."""

    required_columns = [
        "Class_Id",
        "Term",
        "Course_Id",
        "Notes",
        "Class_Type",
        "Status",
        "Max",
        "Session_No",
        "Day",
        "Time",
        "Start_Minute",
        "End_Minute",
        "Period",
        "Weeks",
        "Weeks_List",
        "Room",
    ]

    missing_columns = [
        column for column in required_columns if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing transformer input columns: {missing_columns}")

    if df.empty:
        raise ValueError("Cannot transform an empty schedule.")


def _extract_class_metadata(df: pd.DataFrame) -> pd.DataFrame:
    """
    Extract one metadata record per Class_Id.

    Class-level fields must be consistent across sessions.
    """

    columns = [column for column in CLASS_METADATA_COLUMNS if column in df.columns]

    metadata_columns = [column for column in columns if column != "Class_Id"]

    # Check metadata consistency
    distinct_counts = df.groupby("Class_Id", sort=False)[metadata_columns].nunique(
        dropna=False
    )

    inconsistent = distinct_counts.gt(1)

    if inconsistent.any().any():
        details = {}

        for class_id in inconsistent.index:
            invalid_columns = inconsistent.columns[inconsistent.loc[class_id]].tolist()

            if invalid_columns:
                details[class_id] = invalid_columns

        raise ValueError(f"Inconsistent class metadata: {details}")

    # Keep the first occurrence of each class
    classes = (
        df[columns]
        .drop_duplicates(
            subset=["Class_Id"],
            keep="first",
        )
        .copy()
    )

    return classes.reset_index(drop=True)


# =========================================================
# Main transformer
# =========================================================


def transform_schedule(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """
    Transform validated and parsed timetable data into
    class-level and session-level datasets.

    Input:
        Parsed and validated schedule DataFrame.

    Returns:
        {
            "classes": one row per Class_Id,
            "sessions": one row per schedule session,
        }

    Class-level output includes:
        Class_Id
        Term
        Course_Id
        Notes
        Class_Type
        Status
        Registered_Count
        Max
        Weekly_Periods
        Class_Size_Coefficient
        Teaching_Load

    Session-level output includes:
        Class_Id
        Session_No
        Day
        Day_Name
        Time
        Start_Minute
        End_Minute
        Period
        Weeks
        Weeks_List
        Room
        Session_Periods
    """

    # 1. Validate input structure
    _validate_input_columns(df)

    # 2. Map each session to its teaching periods
    sessions = map_session_periods(df)

    # 3. Add weekday name
    sessions["Day_Name"] = sessions["Day"].map(DAY_MAP)

    if sessions["Day_Name"].isna().any():
        invalid_days = (
            sessions.loc[
                sessions["Day_Name"].isna(),
                "Day",
            ]
            .unique()
            .tolist()
        )

        raise ValueError(f"Unmapped weekdays: {invalid_days}")

    # 4. Extract class-level metadata
    classes = _extract_class_metadata(sessions)

    # 5. Calculate workload for each class
    workload = calculate_class_workload(sessions)

    # 6. Merge metadata and workload
    workload = calculate_class_workload(sessions)

    # Max đã có trong classes, không cần merge lại
    workload_columns = [
        "Class_Id",
        "Weekly_Periods",
        "Class_Size_Coefficient",
        "Teaching_Load",
    ]

    classes = classes.merge(
        workload[workload_columns],
        on="Class_Id",
        how="left",
        validate="one_to_one",
        sort=False,
    )

    if classes["Teaching_Load"].isna().any():
        raise ValueError("Some classes do not have calculated teaching workload.")

    # 7. Select output columns
    classes = classes[
        CLASS_METADATA_COLUMNS
        + [
            "Weekly_Periods",
            "Class_Size_Coefficient",
            "Teaching_Load",
        ]
    ].copy()

    sessions = sessions[SESSION_COLUMNS].copy()

    # 8. Reset indexes
    classes.reset_index(drop=True)
    sessions.reset_index(drop=True)

    # 9. Verify output cardinality
    if len(classes) != df["Class_Id"].nunique():
        raise ValueError("Unexpected number of classes after transformation.")

    if len(sessions) != len(df):
        raise ValueError("Unexpected number of sessions after transformation.")

    return {
        "classes": classes,
        "sessions": sessions,
    }
