from preprocessing.classes.config import OUTPUT_DIR
from preprocessing.classes.loader import load_schedule
from preprocessing.classes.cleaner import clean_schedule
from preprocessing.classes.parsers import parse_schedule
from preprocessing.classes.validator import validate_schedule
from preprocessing.classes.transformer import transform_schedule


def main():
    # 1. Load dữ liệu
    df = load_schedule()
    print(f"Loaded: {len(df)} sessions")

    # 2. Làm sạch
    df = clean_schedule(df)

    # 3. Parse dữ liệu lịch học
    df = parse_schedule(df)

    # 4. Validate
    report = validate_schedule(df)

    if not report["is_valid"]:
        print("Validation failed:")
        for error in report["errors"]:
            print(f"- {error}")
        return

    # 5. Transform
    result = transform_schedule(df)

    classes_df = result["classes"]
    sessions_df = result["sessions"]

    # 6. Export CSV
    classes_path = OUTPUT_DIR / "classes.csv"
    sessions_path = OUTPUT_DIR / "sessions.csv"

    classes_df.to_csv(
        classes_path,
        index=False,
        encoding="utf-8-sig",
    )

    sessions_df.to_csv(
        sessions_path,
        index=False,
        encoding="utf-8-sig",
    )

    print("\nExport completed!")
    print(f"Classes: {len(classes_df)} -> {classes_path}")
    print(f"Sessions: {len(sessions_df)} -> {sessions_path}")

    print("\nClass dataset:")
    print(classes_df.head())

    print("\nSession dataset:")
    print(sessions_df.head())

    from preprocessing.lecturer.run import run_lecturer_preprocessing

    run_lecturer_preprocessing()


if __name__ == "__main__":
    main()
