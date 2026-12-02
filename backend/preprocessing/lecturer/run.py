from preprocessing.lecturer.cleaner import clean_lecturer_data
from preprocessing.lecturer.deduplicator import deduplicate_lecturer_data
from preprocessing.lecturer.exporter import export_lecturer_data
from preprocessing.lecturer.loader import load_lecturer_data
from preprocessing.lecturer.transformer import transform_lecturer_data
from preprocessing.lecturer.validator import validate_lecturer_data


def run_lecturer_preprocessing() -> dict:
    """Execute the complete lecturer preprocessing pipeline."""
    raw_data = load_lecturer_data()
    print("========== LECTURER LOADER ==========")
    for name, frame in raw_data.items():
        print(f"{name}: {len(frame)} rows")

    cleaned_data = clean_lecturer_data(raw_data)
    deduplicated_data, deduplication_stats = deduplicate_lecturer_data(
        cleaned_data
    )

    print("\n========== DEDUPLICATION ==========")
    for name, count in deduplication_stats.items():
        print(f"{name}: {count}")

    report = validate_lecturer_data(deduplicated_data)

    print("\n========== VALIDATION ==========")
    print("Statistics:", report["statistics"])

    for warning in report["warnings"]:
        print(f"[WARNING] {warning['code']}: {warning['message']}")

    for error in report["errors"]:
        print(f"[ERROR] {error['code']}: {error['message']}")

    if not report["is_valid"]:
        print("\nValidation failed. CSV export was skipped.")
        return report

    transformed_data = transform_lecturer_data(deduplicated_data)
    exported_paths = export_lecturer_data(transformed_data)

    print("\n========== EXPORT ==========")
    for name, path in exported_paths.items():
        print(f"{name}: {len(transformed_data[name])} rows -> {path}")

    report["exported_paths"] = exported_paths
    return report


if __name__ == "__main__":
    run_lecturer_preprocessing()
