from pathlib import Path

# ============================================================
# Paths
# ============================================================

PACKAGE_DIR = Path(__file__).resolve().parent
PREPROCESSING_DIR = PACKAGE_DIR.parent
BACKEND_DIR = PREPROCESSING_DIR.parent
DATA_DIR = BACKEND_DIR / "data"

LECTURER_FILE = DATA_DIR / "lecturer.xlsx"
LECTURER_COURSE_FILE = DATA_DIR / "lecturer_course.xlsx"
COURSE_FILE = DATA_DIR / "course.xlsx"

SHEET_NAME = "Sheet1"


# ============================================================
# Source schemas
# ============================================================

LECTURER_REQUIRED_COLUMNS = [
    "Lecturer_ID",
    "staffID",
    "Lecture_name",
    "Email",
    "Position",
    "Degree",
    "Seniority",
]

LECTURER_COURSE_REQUIRED_COLUMNS = [
    "Lecturer_ID",
    "Course_Id",
    "Teaching_Count",
    "Role",
]

COURSE_REQUIRED_COLUMNS = [
    "Course_Id",
    "Course_name",
    "Weight",
    "LT+BT",
    "BT",
    "TN",
]


# ============================================================
# Identifier normalization
# ============================================================

IDENTIFIER_COLUMNS = [
    "Lecturer_ID",
    "Course_Id",
]

LECTURER_ID_PREFIX = "#"

# Duplicate relationship key
LECTURER_COURSE_KEY = [
    "Lecturer_ID",
    "Course_Id",
]


# ============================================================
# Data validation
# ============================================================

TEACHING_COUNT_MIN = 0

VALID_ROLES = {
    "MEMBER",
    "SECRETARY",
    "COORDINATOR",
}

ROLE_MAP = {
    "": "MEMBER",
    "THÀNH VIÊN": "MEMBER",
    "MEMBER": "MEMBER",
    "THƯ KÝ": "SECRETARY",
    "SECRETARY": "SECRETARY",
    "ĐIỀU PHỐI VIÊN": "COORDINATOR",
    "COORDINATOR": "COORDINATOR",
}


# ============================================================
# Output schemas
# ============================================================

LECTURER_OUTPUT_COLUMNS = [
    "Lecturer_ID",
    "staffID",
    "Lecture_name",
    "Email",
    "Position",
    "Degree",
    "Seniority",
]

LECTURER_COURSE_OUTPUT_COLUMNS = [
    "Lecturer_ID",
    "Course_Id",
    "Teaching_Count",
    "Role",
]

# Eligibility is derived later from lecturer-course relations.
# Teaching_Count is retained as historical information only.


# ============================================================
# Output paths
# ============================================================

OUTPUT_DIR = DATA_DIR / "processed"
LECTURER_OUTPUT_FILE = OUTPUT_DIR / "lecturers.csv"
LECTURER_COURSE_OUTPUT_FILE = OUTPUT_DIR / "lecturer_courses.csv"
ELIGIBILITY_OUTPUT_FILE = OUTPUT_DIR / "eligibility.csv"
COURSE_OUTPUT_FILE = OUTPUT_DIR / "courses.csv"


# Explicitly confirmed obsolete lecturer records.
# A record is removed only when both Lecturer_ID and Email match.
OBSOLETE_LECTURER_RECORDS = {
    (
        "002.2023.0046",
        "khanh.nq142306@sis.hust.edu.vn",
    ),
}
