from pathlib import Path

import pandas as pd

from preprocessing.lecturer.config import (
    OUTPUT_DIR,
    LECTURER_OUTPUT_FILE,
    LECTURER_COURSE_OUTPUT_FILE,
    ELIGIBILITY_OUTPUT_FILE,
    COURSE_OUTPUT_FILE,
)


OUTPUT_FILES = {
    "lecturers": LECTURER_OUTPUT_FILE,
    "lecturer_courses": LECTURER_COURSE_OUTPUT_FILE,
    "eligibility": ELIGIBILITY_OUTPUT_FILE,
    "courses": COURSE_OUTPUT_FILE,
}


def export_lecturer_data(
    data: dict[str, pd.DataFrame],
    output_dir: Path = OUTPUT_DIR,
) -> dict[str, Path]:
    """Export transformed lecturer datasets as UTF-8 CSV files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    exported_paths: dict[str, Path] = {}

    for dataset_name, default_path in OUTPUT_FILES.items():
        if dataset_name not in data:
            raise ValueError(
                f"Missing transformed dataset: '{dataset_name}'."
            )

        output_path = output_dir / default_path.name
        data[dataset_name].to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig",
        )
        exported_paths[dataset_name] = output_path

    return exported_paths
