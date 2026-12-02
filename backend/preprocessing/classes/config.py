from pathlib import Path

# =========================================================
# Paths
# =========================================================

PREPROCESSING_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = PREPROCESSING_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
OUTPUT_DIR = DATA_DIR / "processed"

INPUT_FILE = DATA_DIR / "20261.xlsx"
SHEET_NAME = "Sheet1"

# =========================================================
# Input schema
# =========================================================

REQUIRED_COLUMNS = [
    "Class_Id",
    "Term",
    "Course_Id",
    "Notes",
    "Session_No",
    "Day",
    "Time",
    "Period",
    "Weeks",
    "Room",
    "Registered_Count",
    "Max",
    "Status",
    "Class_Type",
]

OPTIONAL_COLUMNS = [
    "Management_Code",
    "Requires_Lab",
]

# =========================================================
# Filtering rules
# =========================================================

CANCELLED_STATUS = "Huỷ lớp"

# =========================================================
# Day mapping
# =========================================================

DAY_MAP = {
    2: "Monday",
    3: "Tuesday",
    4: "Wednesday",
    5: "Thursday",
    6: "Friday",
    7: "Saturday",
    8: "Sunday",
}

# =========================================================
# Column groups for cleaning
# =========================================================

IDENTIFIER_COLUMNS = [
    "Class_Id",
    "Term",
    "Course_Id",
]

TEXT_COLUMNS = [
    "Notes",
    "Period",
    "Room",
    "Status",
    "Class_Type",
]

INTEGER_COLUMNS = [
    "Session_No",
    "Day",
    "Registered_Count",
    "Max",
]


TIME_SLOT_PERIODS = {
    # 2 periods
    "0645-0815": 2,
    "0825-1005": 2,
    "1015-1145": 2,
    "1230-1400": 2,
    "1410-1550": 2,
    "1505-1645": 2,
    "1600-1730": 2,
    # 3 periods
    "0645-0910": 3,
    "0645-0915": 3,
    "0915-1145": 3,
    "0920-1145": 3,
    "1230-1455": 3,
    "1230-1500": 3,
    "1500-1730": 3,
    "1505-1730": 3,
    "1800-2030": 3,
    # 4 periods
    "0645-1005": 4,
    "0825-1145": 4,
    "1230-1550": 4,
    "1410-1730": 4,
    "1505-1805": 4,
    "1800-2100": 4,
    "1800-2130": 4,
    "1830-2130": 4,
    # 5 periods
    "0730-1145": 5,
    "1230-1645": 5,
    # 6 periods
    "0645-1145": 6,
    "1230-1730": 6,
}

CLASS_SIZE_COEFFICIENTS = [
    (40, 1.0),
    (60, 1.1),
    (80, 1.2),
    (100, 1.3),
    (120, 1.4),
    (float("inf"), 1.5),
]
