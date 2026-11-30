from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "data" / "20261_fix.xlsx"

df = pd.read_excel(INPUT_FILE, sheet_name="Sheet1")

# Loại bỏ các lớp đã hủy
cancelled_ids = (
    df.loc[
        df["Status"].astype("string").str.strip().eq("Huỷ lớp"),
        "Class_Id",
    ]
    .dropna()
    .unique()
)

df = df[~df["Class_Id"].isin(cancelled_ids)].copy()

# Chuẩn hóa chuỗi thời gian
df["Time"] = df["Time"].astype("string").str.strip()


def parse_time(time_str):
    """Convert HHMM-HHMM into start and end minutes."""
    import re

    match = re.fullmatch(r"(\d{2})(\d{2})-(\d{2})(\d{2})", time_str)

    if not match:
        raise ValueError(f"Invalid time format: {time_str}")

    sh, sm, eh, em = map(int, match.groups())

    if sh > 23 or eh > 23 or sm > 59 or em > 59:
        raise ValueError(f"Invalid time value: {time_str}")

    start = sh * 60 + sm
    end = eh * 60 + em

    if start >= end:
        raise ValueError(f"Invalid time interval: {time_str}")

    return start, end


# Đếm số lần xuất hiện của từng khung giờ
time_counts = df["Time"].value_counts()

results = []

for time_str, count in time_counts.items():
    try:
        start, end = parse_time(time_str)
        duration = end - start

        results.append(
            {
                "Time": time_str,
                "Start_Minute": start,
                "End_Minute": end,
                "Duration_Minutes": duration,
                "Occurrences": count,
            }
        )

    except ValueError as error:
        print(f"WARNING: {error}")


result_df = pd.DataFrame(results)

result_df = result_df.sort_values(by=["Start_Minute", "End_Minute"]).reset_index(
    drop=True
)

# Thêm cột để điền số tiết sau khi đối chiếu
result_df["Teaching_Periods"] = pd.NA

print("\n=== DISTINCT TIME SLOTS ===")
print(result_df.to_string(index=False))

print(f"\nTotal distinct time slots: {len(result_df)}")
print(f"Total schedule rows: {len(df)}")

output_file = BASE_DIR / "data" / "time_slots.csv"
result_df.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"\nExported to: {output_file}")
