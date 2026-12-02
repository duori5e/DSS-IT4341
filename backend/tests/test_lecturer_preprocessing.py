import pandas as pd

from preprocessing.lecturer.cleaner import clean_lecturer_data
from preprocessing.lecturer.deduplicator import deduplicate_lecturer_data
from preprocessing.lecturer.transformer import transform_lecturer_data
from preprocessing.lecturer.validator import validate_lecturer_data


def _sample_data():
    return {
        "lecturers": pd.DataFrame({
            "Lecturer_ID": ["#001", "#002"],
            "staffID": [1234567890123456, 1234567890123457],
            "Lecture_name": [" Lecturer A ", "Lecturer B"],
            "Email": [" a@example.com ", "b@example.com"],
            "Position": [None, "Giảng viên"],
            "Degree": [None, "Thạc sĩ"],
            "Seniority": [None, "Không"],
        }),
        "lecturer_courses": pd.DataFrame({
            "Lecturer_ID": ["001", "001", "002"],
            "Course_Id": [" it1016 ", "IT1016", "it1110"],
            "Teaching_Count": [0, 0, 2],
            "Role": [None, None, "Thư ký"],
        }),
        "courses": pd.DataFrame({
            "Course_Id": ["IT1016", "IT1110"],
            "Course_name": ["Course A", "Course B"],
            "Weight": ["3(2-0-2-6)", "3(2-0-2-6)"],
            "LT+BT": [2, 2],
            "BT": [0, 0],
            "TN": [2, 2],
        }),
    }


def test_clean_deduplicate_validate_and_transform():
    cleaned = clean_lecturer_data(_sample_data())

    assert cleaned["lecturers"]["Lecturer_ID"].tolist() == ["001", "002"]
    assert cleaned["lecturer_courses"]["Course_Id"].tolist() == [
        "IT1016", "IT1016", "IT1110"
    ]
    assert str(cleaned["lecturer_courses"]["Teaching_Count"].dtype) == "Int64"
    assert cleaned["lecturer_courses"]["Role"].tolist() == [
        "MEMBER", "MEMBER", "SECRETARY"
    ]

    deduplicated, stats = deduplicate_lecturer_data(cleaned)
    assert stats["lecturer_course_rows_removed"] == 1
    assert len(deduplicated["lecturer_courses"]) == 2

    report = validate_lecturer_data(deduplicated)
    assert report["is_valid"] is True

    transformed = transform_lecturer_data(deduplicated)
    assert len(transformed["lecturers"]) == 2
    assert len(transformed["lecturer_courses"]) == 2
    assert len(transformed["eligibility"]) == 2
    assert list(transformed["eligibility"].columns) == [
        "Course_Id", "Lecturer_ID"
    ]


def test_conflicting_lecturer_id_is_reported():
    data = _sample_data()
    data["lecturers"].loc[1, "Lecturer_ID"] = "#001"
    cleaned = clean_lecturer_data(data)
    deduplicated, _ = deduplicate_lecturer_data(cleaned)

    report = validate_lecturer_data(deduplicated)

    assert report["is_valid"] is False
    assert any(
        error["code"] == "DUPLICATE_LECTURER_ID"
        for error in report["errors"]
    )


def test_teaching_count_zero_does_not_remove_eligibility():
    data = _sample_data()
    cleaned = clean_lecturer_data(data)
    deduplicated, _ = deduplicate_lecturer_data(cleaned)

    report = validate_lecturer_data(deduplicated)
    assert report["is_valid"] is True

    transformed = transform_lecturer_data(deduplicated)
    pair = transformed["eligibility"].query(
        "Course_Id == 'IT1016' and Lecturer_ID == '001'"
    )
    assert len(pair) == 1


def test_confirmed_obsolete_lecturer_record_is_removed():
    data = _sample_data()
    data["lecturers"] = pd.concat(
        [
            data["lecturers"],
            pd.DataFrame({
                "Lecturer_ID": ["#002.2023.0046", "#002.2023.0046"],
                "staffID": [5458593566425089, 4514493891608576],
                "Lecture_name": [
                    "Nguyễn Quốc Khánh",
                    "Nguyễn Quốc Khánh (old)",
                ],
                "Email": [
                    "khanh.nguyenquoc@hust.edu.vn",
                    "khanh.nq142306@sis.hust.edu.vn",
                ],
                "Position": [None, None],
                "Degree": [None, None],
                "Seniority": [None, None],
            }),
        ],
        ignore_index=True,
    )

    cleaned = clean_lecturer_data(data)
    deduplicated, stats = deduplicate_lecturer_data(cleaned)

    khanh = deduplicated["lecturers"].query(
        "Lecturer_ID == '002.2023.0046'"
    )
    assert len(khanh) == 1
    assert khanh.iloc[0]["Email"] == "khanh.nguyenquoc@hust.edu.vn"
    assert stats["obsolete_lecturer_rows_removed"] == 1
