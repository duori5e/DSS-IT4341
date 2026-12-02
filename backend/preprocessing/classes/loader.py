import pandas as pd

from preprocessing.classes.config import (
    INPUT_FILE,
    SHEET_NAME,
    REQUIRED_COLUMNS,
    CANCELLED_STATUS,
)


def load_schedule(
    input_file=INPUT_FILE,
    sheet_name=SHEET_NAME,
    verbose=True,
):
    """
    Load raw timetable data and remove cancelled classes.

    Returns:
        pd.DataFrame: Filtered raw schedule data.
    """

    # 1. Load Excel
    df = pd.read_excel(
        input_file,
        sheet_name=sheet_name,
    )

    # 2. Validate input schema
    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]

    if missing_columns:
        raise ValueError("Missing required columns: " + ", ".join(missing_columns))

    # 3. Keep only columns required by preprocessing
    df = df[REQUIRED_COLUMNS].copy()

    # 4. Identify cancelled classes
    cancelled_mask = df["Status"].astype("string").str.strip().eq(CANCELLED_STATUS)

    cancelled_class_ids = df.loc[cancelled_mask, "Class_Id"].dropna().unique()

    # 5. Remove all sessions belonging to cancelled classes
    filtered_df = df[~df["Class_Id"].isin(cancelled_class_ids)].copy()

    filtered_df.reset_index(drop=True, inplace=True)

    # 6. Display summary
    if verbose:
        print("========== LOADER SUMMARY ==========")
        print(f"Input file       : {input_file}")
        print(f"Sheet            : {sheet_name}")
        print(f"Original rows    : {len(df)}")
        print(f"Cancelled classes: {len(cancelled_class_ids)}")
        print(f"Cancelled rows   : {cancelled_mask.sum()}")
        print(f"Remaining rows  : {len(filtered_df)}")
        print("Remaining classes: " f"{filtered_df['Class_Id'].nunique()}")
        print("=================================")

    return filtered_df
