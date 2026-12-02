import re

import pandas as pd

from preprocessing.classes.config import DAY_MAP

# =========================================================
# Day parser
# =========================================================


def parse_day(value) -> int:
    """
    Validate and return weekday code.

    Mapping:
        2 = Monday
        ...
        8 = Sunday
    """

    if pd.isna(value):
        raise ValueError("Day is missing.")

    try:
        day = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid Day value: {value!r}")

    if day not in DAY_MAP:
        raise ValueError(f"Day must be one of {list(DAY_MAP)}, got {day}.")

    return day


# =========================================================
# Time parser
# =========================================================

TIME_PATTERN = re.compile(r"^(\d{2})(\d{2})-(\d{2})(\d{2})$")


def _to_minutes(hour: int, minute: int) -> int:
    """Convert HH:MM into minutes since midnight."""

    if not 0 <= hour <= 23:
        raise ValueError(f"Hour must be between 0 and 23, got {hour}.")

    if not 0 <= minute <= 59:
        raise ValueError(f"Minute must be between 0 and 59, got {minute}.")

    return hour * 60 + minute


def parse_time(value) -> tuple[int, int]:
    """
    Parse a time range in HHMM-HHMM format.

    Returns:
        (start_minute, end_minute)
    """

    if pd.isna(value):
        raise ValueError("Time is missing.")

    time_str = str(value).strip()
    match = TIME_PATTERN.fullmatch(time_str)

    if not match:
        raise ValueError(f"Invalid Time format: {value!r}. Expected HHMM-HHMM.")

    start_hour, start_minute = int(match.group(1)), int(match.group(2))
    end_hour, end_minute = int(match.group(3)), int(match.group(4))

    start = _to_minutes(start_hour, start_minute)
    end = _to_minutes(end_hour, end_minute)

    if start >= end:
        raise ValueError(f"End time must be after start time: {time_str!r}.")

    return start, end


# =========================================================
# Weeks parser
# =========================================================

WEEK_TOKEN_PATTERN = re.compile(r"^(\d+)(?:\s*-\s*(\d+))?$")


def parse_weeks(value) -> list[int]:
    """
    Parse week expressions.

    Examples:
        "2-9,11-18" -> [2, 3, ..., 9, 11, ..., 18]
        "2,3,4,5,6" -> [2, 3, 4, 5, 6]
        "7,9,12"    -> [7, 9, 12]

    Week numbers are not restricted to a fixed maximum.
    """

    if pd.isna(value):
        raise ValueError("Weeks is missing.")

    weeks_str = str(value).strip()

    if not weeks_str:
        raise ValueError("Weeks is empty.")

    weeks = set()

    for token in weeks_str.split(","):
        token = token.strip()

        if not token:
            raise ValueError(f"Invalid empty token in Weeks: {value!r}.")

        match = WEEK_TOKEN_PATTERN.fullmatch(token)

        if not match:
            raise ValueError(f"Invalid week expression: {token!r}.")

        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else start

        if start < 1 or end < 1:
            raise ValueError(f"Week numbers must be positive: {token!r}.")

        if start > end:
            raise ValueError(f"Week range start exceeds end: {token!r}.")

        expanded = set(range(start, end + 1))

        if weeks.intersection(expanded):
            raise ValueError(f"Duplicate weeks found in expression: {value!r}.")

        weeks.update(expanded)

    return sorted(weeks)


# =========================================================
# DataFrame parser
# =========================================================


def parse_schedule(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse Day, Time and Weeks for every schedule row.

    Adds:
        Start_Minute
        End_Minute
        Weeks_List

    Original Day, Time and Weeks columns are preserved.
    """

    parsed_df = df.copy()

    required_columns = ["Class_Id", "Session_No", "Day", "Time", "Weeks"]
    missing_columns = [
        column for column in required_columns if column not in parsed_df.columns
    ]

    if missing_columns:
        raise ValueError("Missing columns for parsing: " + ", ".join(missing_columns))

    start_minutes = []
    end_minutes = []
    weeks_lists = []

    for _, row in parsed_df.iterrows():
        context = f"Class_Id={row['Class_Id']}, " f"Session_No={row['Session_No']}"

        try:
            day = parse_day(row["Day"])
            start, end = parse_time(row["Time"])
            weeks = parse_weeks(row["Weeks"])
        except ValueError as exc:
            raise ValueError(f"{context}: {exc}") from exc

        start_minutes.append(start)
        end_minutes.append(end)
        weeks_lists.append(weeks)

    parsed_df["Day"] = parsed_df["Day"].astype("Int64")
    parsed_df["Start_Minute"] = pd.array(
        start_minutes,
        dtype="Int64",
    )
    parsed_df["End_Minute"] = pd.array(
        end_minutes,
        dtype="Int64",
    )
    parsed_df["Weeks_List"] = weeks_lists

    return parsed_df
