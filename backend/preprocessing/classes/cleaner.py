import pandas as pd

from preprocessing.classes.config import (
    REQUIRED_COLUMNS,
    IDENTIFIER_COLUMNS,
    TEXT_COLUMNS,
    INTEGER_COLUMNS,
)


def _normalize_string_columns(
    df: pd.DataFrame,
    columns: list[str],
) -> None:
    """
    Trim leading/trailing whitespace and collapse
    consecutive whitespace in string columns.
    Missing values remain as pd.NA.
    """

    for column in columns:
        df[column] = (
            df[column].astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
        )

        # Convert empty strings to missing values.
        df[column] = df[column].replace("", pd.NA)


def _normalize_integer_columns(
    df: pd.DataFrame,
    columns: list[str],
) -> None:
    """
    Convert numeric columns to pandas nullable Int64.
    Missing values are preserved.
    Non-numeric or fractional values raise an error.
    """

    for column in columns:
        numeric = pd.to_numeric(
            df[column],
            errors="raise",
        )

        non_null = numeric.dropna()

        if not non_null.mod(1).eq(0).all():
            raise ValueError(f"Column '{column}' contains non-integer values.")

        df[column] = numeric.astype("Int64")


def clean_schedule(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize raw timetable data.

    This function:
    - Validates required columns.
    - Normalizes identifiers and text.
    - Converts numeric fields to nullable integers.
    - Preserves missing values.
    - Does not parse Time or Weeks.

    Returns:
        pd.DataFrame: Cleaned timetable data.
    """

    cleaned_df = df.copy()

    # 1. Check required columns
    missing_columns = [
        column for column in REQUIRED_COLUMNS if column not in cleaned_df.columns
    ]

    if missing_columns:
        raise ValueError("Missing required columns: " + ", ".join(missing_columns))

    # 2. Keep only preprocessing columns
    cleaned_df = cleaned_df[REQUIRED_COLUMNS].copy()

    # 3. Normalize identifiers
    _normalize_string_columns(
        cleaned_df,
        IDENTIFIER_COLUMNS,
    )

    # 4. Normalize text fields
    _normalize_string_columns(
        cleaned_df,
        TEXT_COLUMNS,
    )

    # 5. Normalize integer fields
    _normalize_integer_columns(
        cleaned_df,
        INTEGER_COLUMNS,
    )

    return cleaned_df
