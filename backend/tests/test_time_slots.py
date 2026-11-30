import pytest

import pandas as pd

from preprocessing.classes.config import TIME_SLOT_PERIODS


def test_all_time_slots_are_mapped():
    df = pd.read_excel(
        "data/20261.xlsx",
        sheet_name="Sheet1",
    )

    cancelled_ids = (
        df.loc[
            df["Status"].astype("string").str.strip().eq("Huỷ lớp"),
            "Class_Id",
        ]
        .dropna()
        .unique()
    )

    df = df[~df["Class_Id"].isin(cancelled_ids)]

    actual_slots = set(df["Time"].dropna().str.strip())
    mapped_slots = set(TIME_SLOT_PERIODS)

    unmapped = actual_slots - mapped_slots

    assert not unmapped, f"Unmapped time slots: {sorted(unmapped)}"
