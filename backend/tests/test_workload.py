import pandas as pd
import pytest

from preprocessing.classes.workload import calculate_class_workload


def make_sessions(
    class_id: int,
    max_students: int,
    sessions: list[tuple[int, list[int]]],
) -> pd.DataFrame:
    """
    Create session data for one class.

    Each tuple contains:
        (session_periods, weeks_list)
    """
    return pd.DataFrame(
        {
            "Class_Id": [class_id] * len(sessions),
            "Max": [max_students] * len(sessions),
            "Session_Periods": [periods for periods, _ in sessions],
            "Weeks_List": [weeks for _, weeks in sessions],
        }
    )


def test_calculate_workload_with_different_session_weeks():
    """Each session must use its own number of teaching weeks."""
    df = make_sessions(
        class_id=1,
        max_students=40,
        sessions=[
            (2, [1, 2, 3, 4, 5]),
            (3, [1, 2, 3]),
        ],
    )

    result = calculate_class_workload(df)

    assert len(result) == 1

    row = result.iloc[0]

    assert row["Weekly_Periods"] == 5
    assert row["Semester_Periods"] == 19
    assert row["Class_Size_Coefficient"] == 1.0
    assert row["Teaching_Load"] == 19.0


def test_calculate_workload_with_different_classes():
    """Classes with different teaching weeks must have different loads."""
    df = pd.concat(
        [
            make_sessions(1, 40, [(3, [1, 2, 3, 4, 5])]),
            make_sessions(2, 40, [(3, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10])]),
        ],
        ignore_index=True,
    )

    result = calculate_class_workload(df)
    result = result.set_index("Class_Id")

    assert result.loc[1, "Semester_Periods"] == 15
    assert result.loc[2, "Semester_Periods"] == 30

    assert result.loc[1, "Teaching_Load"] == 15.0
    assert result.loc[2, "Teaching_Load"] == 30.0


def test_calculate_workload_applies_class_size_coefficient():
    """Teaching load must include the class size coefficient."""
    df = make_sessions(
        class_id=1,
        max_students=60,
        sessions=[
            (3, [1, 2, 3, 4]),
        ],
    )

    result = calculate_class_workload(df)
    row = result.iloc[0]

    assert row["Semester_Periods"] == 12
    assert row["Class_Size_Coefficient"] == 1.1
    assert row["Teaching_Load"] == pytest.approx(13.2)


def test_calculate_workload_returns_one_row_per_class():
    """Multiple sessions of a class must be aggregated into one row."""
    df = make_sessions(
        class_id=1,
        max_students=40,
        sessions=[
            (2, [1, 2, 3]),
            (3, [1, 2, 3]),
            (2, [1, 2]),
        ],
    )

    result = calculate_class_workload(df)

    assert len(result) == 1
    assert result.iloc[0]["Weekly_Periods"] == 7
    assert result.iloc[0]["Semester_Periods"] == 19


@pytest.mark.parametrize(
    "weeks",
    [
        [],
        None,
        [1, 2, 2],
        [0, 1, 2],
        [-1, 1],
        ["1", "2"],
    ],
)
def test_calculate_workload_rejects_invalid_weeks(weeks):
    """Invalid week lists must be rejected."""
    df = pd.DataFrame(
        {
            "Class_Id": [1],
            "Max": [40],
            "Session_Periods": [3],
            "Weeks_List": [weeks],
        }
    )

    with pytest.raises(ValueError):
        calculate_class_workload(df)


def test_calculate_workload_rejects_missing_columns():
    df = pd.DataFrame(
        {
            "Class_Id": [1],
            "Max": [40],
            "Session_Periods": [3],
        }
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        calculate_class_workload(df)


def test_calculate_workload_rejects_empty_dataframe():
    df = pd.DataFrame(
        columns=[
            "Class_Id",
            "Max",
            "Session_Periods",
            "Weeks_List",
        ]
    )

    with pytest.raises(ValueError, match="empty data"):
        calculate_class_workload(df)


def test_calculate_workload_rejects_inconsistent_max():
    """Max must be consistent across sessions of the same class."""
    df = pd.DataFrame(
        {
            "Class_Id": [1, 1],
            "Max": [40, 60],
            "Session_Periods": [2, 3],
            "Weeks_List": [
                [1, 2, 3],
                [1, 2, 3],
            ],
        }
    )

    with pytest.raises(ValueError, match="Inconsistent Max"):
        calculate_class_workload(df)
