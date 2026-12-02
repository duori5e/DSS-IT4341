import pandas as pd

from preprocessing.classes.validator import validate_schedule


def make_valid_schedule():
    return pd.DataFrame(
        [
            {
                "Class_Id": "C001",
                "Term": "20261",
                "Course_Id": "IT001",
                "Session_No": 1,
                "Day": 2,
                "Start_Minute": 450,
                "End_Minute": 600,
                "Weeks_List": [2, 3, 4, 5],
            },
            {
                "Class_Id": "C001",
                "Term": "20261",
                "Course_Id": "IT001",
                "Session_No": 2,
                "Day": 4,
                "Start_Minute": 450,
                "End_Minute": 600,
                "Weeks_List": [2, 3, 4, 5],
            },
            {
                "Class_Id": "C002",
                "Term": "20261",
                "Course_Id": "IT002",
                "Session_No": 1,
                "Day": 2,
                "Start_Minute": 600,
                "End_Minute": 750,
                "Weeks_List": [1, 10, 11],
            },
        ]
    )


def test_valid_schedule():
    result = validate_schedule(make_valid_schedule())

    assert result["is_valid"] is True
    assert result["errors"] == []
    assert result["statistics"]["total_sessions"] == 3
    assert result["statistics"]["total_classes"] == 2


def test_invalid_day():
    df = make_valid_schedule()
    df.loc[0, "Day"] = 9

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "INVALID_DAY" for e in result["errors"])


def test_invalid_time_interval():
    df = make_valid_schedule()
    df.loc[0, "End_Minute"] = 400

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "INVALID_TIME_INTERVAL" for e in result["errors"])


def test_empty_weeks():
    df = make_valid_schedule()
    df.at[0, "Weeks_List"] = []

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "INVALID_WEEKS" for e in result["errors"])


def test_duplicate_session_no():
    df = make_valid_schedule()
    df.loc[1, "Session_No"] = 1

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "DUPLICATE_SESSION_NO" for e in result["errors"])


def test_inconsistent_course_id():
    df = make_valid_schedule()
    df.loc[1, "Course_Id"] = "IT999"

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "INCONSISTENT_CLASS_METADATA" for e in result["errors"])


def test_duplicate_session():
    df = make_valid_schedule()

    df.loc[1, "Day"] = 2
    df.loc[1, "Start_Minute"] = 450
    df.loc[1, "End_Minute"] = 600

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "DUPLICATE_SESSION" for e in result["errors"])


def test_missing_required_column():
    df = make_valid_schedule().drop(columns=["Weeks_List"])

    result = validate_schedule(df)

    assert result["is_valid"] is False
    assert any(e["code"] == "MISSING_COLUMN" for e in result["errors"])
