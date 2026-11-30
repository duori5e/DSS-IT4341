import pandas as pd
import pytest

from preprocessing.classes.workload import (
    map_session_periods,
    calculate_class_workload,
    get_class_size_coefficient,
)


def test_map_session_periods():
    df = pd.DataFrame(
        {
            "Time": ["0645-0915", "1230-1730", "1505-1645"],
        }
    )

    result = map_session_periods(df)

    assert result["Session_Periods"].tolist() == [3, 6, 2]


def test_unmapped_time_slot():
    df = pd.DataFrame(
        {
            "Time": ["0700-0900"],
        }
    )

    with pytest.raises(ValueError, match="Unmapped time slots"):
        map_session_periods(df)


@pytest.mark.parametrize(
    "max_students, expected",
    [
        (40, 1.0),
        (41, 1.1),
        (60, 1.1),
        (61, 1.2),
        (80, 1.2),
        (81, 1.3),
        (100, 1.3),
        (101, 1.4),
        (120, 1.4),
        (121, 1.5),
        (200, 1.5),
    ],
)
def test_class_size_coefficient(max_students, expected):
    assert get_class_size_coefficient(max_students) == expected


@pytest.mark.parametrize("invalid_max", [0, -1, None, 40.5])
def test_invalid_class_size(invalid_max):
    with pytest.raises(ValueError):
        get_class_size_coefficient(invalid_max)


def test_calculate_class_workload():
    df = pd.DataFrame(
        {
            "Class_Id": ["C001", "C001", "C002"],
            "Max": [75, 75, 50],
            "Session_Periods": [3, 6, 3],
        }
    )

    result = calculate_class_workload(df)

    c001 = result[result["Class_Id"] == "C001"].iloc[0]
    c002 = result[result["Class_Id"] == "C002"].iloc[0]

    assert c001["Weekly_Periods"] == 9
    assert c001["Class_Size_Coefficient"] == 1.2
    assert c001["Teaching_Load"] == pytest.approx(10.8)

    assert c002["Weekly_Periods"] == 3
    assert c002["Class_Size_Coefficient"] == 1.1
    assert c002["Teaching_Load"] == pytest.approx(3.3)


def test_inconsistent_max():
    df = pd.DataFrame(
        {
            "Class_Id": ["C001", "C001"],
            "Max": [50, 60],
            "Session_Periods": [3, 3],
        }
    )

    with pytest.raises(ValueError, match="Inconsistent Max"):
        calculate_class_workload(df)
