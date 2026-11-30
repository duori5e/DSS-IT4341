from collections import defaultdict

import pandas as pd

REQUIRED_COLUMNS = [
    "Class_Id",
    "Term",
    "Course_Id",
    "Session_No",
    "Day",
    "Start_Minute",
    "End_Minute",
    "Weeks_List",
]


VALID_DAYS = set(range(2, 9))


def _is_valid_weeks(weeks):
    """Check whether Weeks_List contains valid, unique positive integers."""
    if not isinstance(weeks, (list, tuple)):
        return False

    if not weeks:
        return False

    if any(
        not isinstance(week, int) or isinstance(week, bool) or week <= 0
        for week in weeks
    ):
        return False

    return len(weeks) == len(set(weeks))


def _normalize_weeks(weeks):
    """Convert a valid week collection into a comparable tuple."""
    return tuple(sorted(weeks))


def validate_schedule(df: pd.DataFrame) -> dict:
    """
    Validate parsed timetable data.

    Returns:
        {
            "is_valid": bool,
            "errors": list[dict],
            "warnings": list[dict],
            "statistics": dict,
        }
    """
    errors = []
    warnings = []

    def add_error(code, message, index=None, class_id=None, session_no=None):
        errors.append(
            {
                "code": code,
                "message": message,
                "row": index,
                "class_id": class_id,
                "session_no": session_no,
            }
        )

    def add_warning(code, message, index=None, class_id=None, session_no=None):
        warnings.append(
            {
                "code": code,
                "message": message,
                "row": index,
                "class_id": class_id,
                "session_no": session_no,
            }
        )

    # 1. Check required columns
    missing_columns = [
        column for column in REQUIRED_COLUMNS if column not in df.columns
    ]

    if missing_columns:
        for column in missing_columns:
            add_error(
                "MISSING_COLUMN",
                f"Missing required column: {column}",
            )

        return {
            "is_valid": False,
            "errors": errors,
            "warnings": warnings,
            "statistics": {},
        }

    # 2. Check empty dataset
    if df.empty:
        add_error("EMPTY_DATASET", "Schedule dataset is empty.")

        return {
            "is_valid": False,
            "errors": errors,
            "warnings": warnings,
            "statistics": {
                "total_sessions": 0,
                "total_classes": 0,
            },
        }

    # 3. Check missing values
    for column in REQUIRED_COLUMNS:
        missing_rows = df.index[df[column].isna()].tolist()

        for index in missing_rows:
            add_error(
                "MISSING_VALUE",
                f"Missing value in column '{column}'.",
                index=index,
            )

    # Continue with rows that have all required values
    valid_rows = df.dropna(subset=REQUIRED_COLUMNS)

    # 4. Check individual session fields
    for index, row in valid_rows.iterrows():
        class_id = row["Class_Id"]
        session_no = row["Session_No"]

        # Day
        day = row["Day"]

        if (
            not isinstance(day, (int, float))
            or isinstance(day, bool)
            or day not in VALID_DAYS
        ):
            add_error(
                "INVALID_DAY",
                f"Day must be an integer from 2 to 8, got {day!r}.",
                index,
                class_id,
                session_no,
            )

        # Session_No
        if (
            not isinstance(session_no, (int, float))
            or isinstance(session_no, bool)
            or session_no <= 0
            or not float(session_no).is_integer()
        ):
            add_error(
                "INVALID_SESSION_NO",
                f"Session_No must be a positive integer, got {session_no!r}.",
                index,
                class_id,
                session_no,
            )

        # Time interval
        start = row["Start_Minute"]
        end = row["End_Minute"]

        valid_time = (
            isinstance(start, (int, float))
            and not isinstance(start, bool)
            and isinstance(end, (int, float))
            and not isinstance(end, bool)
            and float(start).is_integer()
            and float(end).is_integer()
            and 0 <= start < end <= 1440
        )

        if not valid_time:
            add_error(
                "INVALID_TIME_INTERVAL",
                f"Invalid time interval: {start!r} - {end!r}.",
                index,
                class_id,
                session_no,
            )

        # Weeks
        weeks = row["Weeks_List"]

        if not _is_valid_weeks(weeks):
            add_error(
                "INVALID_WEEKS",
                f"Weeks_List must contain unique positive integers, got {weeks!r}.",
                index,
                class_id,
                session_no,
            )

    # 5. Check consistency within each class
    for class_id, group in valid_rows.groupby("Class_Id", sort=False):
        for column in ["Term", "Course_Id"]:
            distinct_values = group[column].nunique(dropna=False)

            if distinct_values > 1:
                add_error(
                    "INCONSISTENT_CLASS_METADATA",
                    f"Class {class_id} has multiple values for '{column}'.",
                    class_id=class_id,
                )

        duplicated_sessions = group[group["Session_No"].duplicated(keep=False)]

        for index, row in duplicated_sessions.iterrows():
            add_error(
                "DUPLICATE_SESSION_NO",
                f"Session_No {row['Session_No']} appears more than once "
                f"in class {class_id}.",
                index,
                class_id,
                row["Session_No"],
            )

    # 6. Check duplicated sessions
    seen_sessions = {}

    for index, row in valid_rows.iterrows():
        weeks = row["Weeks_List"]

        if not _is_valid_weeks(weeks):
            continue

        key = (
            row["Class_Id"],
            row["Day"],
            row["Start_Minute"],
            row["End_Minute"],
            _normalize_weeks(weeks),
        )

        if key in seen_sessions:
            add_error(
                "DUPLICATE_SESSION",
                f"Session duplicates row {seen_sessions[key]}.",
                index,
                row["Class_Id"],
                row["Session_No"],
            )
        else:
            seen_sessions[key] = index

    # 7. Statistics
    statistics = {
        "total_sessions": len(df),
        "total_classes": df["Class_Id"].nunique(),
        "total_errors": len(errors),
        "total_warnings": len(warnings),
    }

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "statistics": statistics,
    }
