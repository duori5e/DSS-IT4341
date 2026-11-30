import pandas as pd
import pytest

from preprocessing.classes.transformer import transform_schedule


def make_schedule():
    return pd.DataFrame(
        [
            {
                "Class_Id": "C001",
                "Term": "20261",
                "Course_Id": "IT001",
                "Notes": "Course A",
                "Class_Type": "LT",
                "Status": "Đăng ký",
                "Registered_Count": 35,
                "Max": 40,
                "Session_No": 1,
                "Day": 2,
                "Time": "0645-0915",
                "Start_Minute": 405,
                "End_Minute": 555,
                "Period": "Sáng",
                "Weeks": "2-9",
                "Weeks_List": [2, 3, 4, 5, 6, 7, 8, 9],
                "Room": "D3-401",
            },
            {
                "Class_Id": "C001",
                "Term": "20261",
                "Course_Id": "IT001",
                "Notes": "Course A",
                "Class_Type": "LT",
                "Status": "Đăng ký",
                "Registered_Count": 35,
                "Max": 40,
                "Session_No": 2,
                "Day": 4,
                "Time": "1230-1730",
                "Start_Minute": 750,
                "End_Minute": 1050,
                "Period": "Chiều",
                "Weeks": "2-9",
                "Weeks_List": [2, 3, 4, 5, 6, 7, 8, 9],
                "Room": "D3-401",
            },
            {
                "Class_Id": "C002",
                "Term": "20261",
                "Course_Id": "IT002",
                "Notes": "Course B",
                "Class_Type": "TN",
                "Status": "Đăng ký",
                "Registered_Count": 55,
                "Max": 60,
                "Session_No": 1,
                "Day": 3,
                "Time": "1500-1730",
                "Start_Minute": 900,
                "End_Minute": 1050,
                "Period": "Chiều",
                "Weeks": "1,10,11",
                "Weeks_List": [1, 10, 11],
                "Room": "B1-106",
            },
        ]
    )


def test_transform_schedule():
    result = transform_schedule(make_schedule())

    classes = result["classes"]
    sessions = result["sessions"]

    assert len(classes) == 2
    assert len(sessions) == 3

    assert classes["Class_Id"].is_unique

    c001 = classes[classes["Class_Id"] == "C001"].iloc[0]

    assert c001["Weekly_Periods"] == 9
    assert c001["Semester_Periods"] == 72
    assert c001["Class_Size_Coefficient"] == 1.0
    assert c001["Teaching_Load"] == pytest.approx(72.0)


def test_session_periods_are_mapped():
    result = transform_schedule(make_schedule())

    sessions = result["sessions"]

    assert sessions["Session_Periods"].tolist() == [3, 6, 3]


def test_weekday_names_are_mapped():
    result = transform_schedule(make_schedule())

    sessions = result["sessions"]

    assert sessions["Day_Name"].tolist() == [
        "Monday",
        "Wednesday",
        "Tuesday",
    ]


def test_class_metadata_is_unique():
    result = transform_schedule(make_schedule())

    classes = result["classes"]

    assert classes["Class_Id"].nunique() == len(classes)


def test_inconsistent_class_metadata():
    df = make_schedule()
    df.loc[1, "Course_Id"] = "IT999"

    with pytest.raises(ValueError, match="Inconsistent class metadata"):
        transform_schedule(df)


def test_unmapped_time_slot():
    df = make_schedule()
    df.loc[0, "Time"] = "0700-0900"

    with pytest.raises(ValueError, match="Unmapped time slots"):
        transform_schedule(df)


def test_empty_schedule():
    df = make_schedule().iloc[0:0]

    with pytest.raises(ValueError, match="empty"):
        transform_schedule(df)
