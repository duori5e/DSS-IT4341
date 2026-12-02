import csv
from pathlib import Path

import numpy as np
import pandas as pd

from ga.models import Chromosome, GAProblem
from ga.builder import load_problem
from ga.initialization import initialize_population


def calculate_diversity(
    population: list[Chromosome],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Calculate pairwise Hamming distance between chromosomes.

    Returns:
        pairwise_df:
            One row per chromosome pair.

        summary_df:
            Diversity statistics for each chromosome.
    """
    pairwise_rows = []
    chromosome_distances: dict[int, list[int]] = {i: [] for i in range(len(population))}

    for i in range(len(population)):
        for j in range(i + 1, len(population)):
            distance = int(np.count_nonzero(population[i].genes != population[j].genes))

            distance_ratio = distance / len(population[i].genes)

            pairwise_rows.append(
                {
                    "Chromosome_A": i,
                    "Chromosome_B": j,
                    "Different_Genes": distance,
                    "Different_Ratio": distance_ratio,
                }
            )

            chromosome_distances[i].append(distance)
            chromosome_distances[j].append(distance)

    pairwise_df = pd.DataFrame(pairwise_rows)

    summary_rows = []

    for chromosome_id, distances in chromosome_distances.items():
        distance_array = np.asarray(distances, dtype=np.int32)

        summary_rows.append(
            {
                "Chromosome_ID": chromosome_id,
                "Mean_Distance": float(distance_array.mean()),
                "Min_Distance": int(distance_array.min()),
                "Max_Distance": int(distance_array.max()),
                "Mean_Distance_Ratio": float(
                    distance_array.mean() / len(population[chromosome_id].genes)
                ),
            }
        )

    summary_df = pd.DataFrame(summary_rows)

    return pairwise_df, summary_df


def calculate_lecturer_loads(
    problem: GAProblem,
    population: list[Chromosome],
) -> pd.DataFrame:
    """
    Calculate assigned class count and total teaching load
    for every lecturer in every chromosome.
    """
    rows = []

    for chromosome_id, chromosome in enumerate(population):
        lecturer_class_counts = np.zeros(
            problem.number_of_lecturers,
            dtype=np.int32,
        )

        lecturer_loads = np.zeros(
            problem.number_of_lecturers,
            dtype=np.float32,
        )

        for class_idx, lecturer_idx in enumerate(chromosome.genes):
            lecturer_class_counts[lecturer_idx] += 1
            lecturer_loads[lecturer_idx] += problem.teaching_loads[class_idx]

        for lecturer_idx, lecturer_id in enumerate(problem.lecturer_idx_to_id):
            lecturer = problem.lecturers[lecturer_id]

            rows.append(
                {
                    "Chromosome_ID": chromosome_id,
                    "Lecturer_ID": lecturer_id,
                    "Lecturer_Name": lecturer.name,
                    "Assigned_Classes": int(lecturer_class_counts[lecturer_idx]),
                    "Total_Teaching_Load": float(lecturer_loads[lecturer_idx]),
                }
            )

    return pd.DataFrame(rows)


def calculate_load_summary(
    lecturer_loads_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Summarize teaching load distribution for each chromosome.

    Min, max and average are calculated over lecturers
    who receive at least one class.
    """
    rows = []

    for chromosome_id, group in lecturer_loads_df.groupby("Chromosome_ID"):
        active_loads = group.loc[
            group["Assigned_Classes"] > 0,
            "Total_Teaching_Load",
        ]

        rows.append(
            {
                "Chromosome_ID": int(chromosome_id),
                "Active_Lecturers": len(active_loads),
                "Min_Load": float(active_loads.min()),
                "Max_Load": float(active_loads.max()),
                "Avg_Load": float(active_loads.mean()),
                "Load_Std": float(active_loads.std(ddof=0)),
            }
        )

    return pd.DataFrame(rows)


def export_measurements(
    output_dir: str | Path,
    population: list[Chromosome],
    problem: GAProblem,
) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 1. Pairwise diversity
    pairwise_df, diversity_summary_df = calculate_diversity(population)

    pairwise_df.to_csv(
        output_path / "initialization_diversity_pairs.csv",
        index=False,
        encoding="utf-8-sig",
    )

    diversity_summary_df.to_csv(
        output_path / "initialization_diversity_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # 2. Lecturer workload distribution
    lecturer_loads_df = calculate_lecturer_loads(
        problem,
        population,
    )

    lecturer_loads_df.to_csv(
        output_path / "initialization_lecturer_loads.csv",
        index=False,
        encoding="utf-8-sig",
    )

    load_summary_df = calculate_load_summary(lecturer_loads_df)

    load_summary_df.to_csv(
        output_path / "initialization_load_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("\nMeasurement results:")
    print(f"Chromosome pairs: {len(pairwise_df)}")
    print(
        "Mean pairwise Hamming distance:",
        round(pairwise_df["Different_Genes"].mean(), 2),
    )
    print(
        "Mean pairwise difference ratio:",
        f"{pairwise_df['Different_Ratio'].mean():.2%}",
    )

    print("\nTeaching load statistics:")
    print(
        load_summary_df[
            ["Active_Lecturers", "Min_Load", "Max_Load", "Avg_Load", "Load_Std"]
        ]
        .describe()
        .round(2)
    )

    print(f"\nMeasurement files exported to: {output_path}")


def validate_chromosome(problem, chromosome):
    genes = chromosome.genes

    assert genes.shape == (problem.number_of_classes,)
    assert genes.dtype == np.int16

    for class_idx, lecturer_idx in enumerate(genes):
        assert int(lecturer_idx) in problem.candidates_by_class[class_idx]

    conflict_count = 0

    for class_idx, neighbors in enumerate(problem.conflicts_by_class):
        for neighbor_idx in neighbors:
            if class_idx < neighbor_idx:
                if genes[class_idx] == genes[neighbor_idx]:
                    conflict_count += 1

    for class_idx, lecturer_idx in problem.fixed_assignments.items():
        assert genes[class_idx] == lecturer_idx

    return conflict_count


def export_results(problem, population, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)

    summary_path = output_dir / "initialization_summary.csv"
    assignments_path = output_dir / "initialization_assignments.csv"

    summary_rows = []
    assignment_rows = []

    for chromosome_idx, chromosome in enumerate(population, start=1):
        conflict_count = validate_chromosome(problem, chromosome)

        lecturer_loads = np.zeros(
            problem.number_of_lecturers,
            dtype=np.float32,
        )

        for class_idx, lecturer_idx in enumerate(chromosome.genes):
            lecturer_idx = int(lecturer_idx)
            scheduled_class = problem.classes[problem.class_idx_to_id[class_idx]]

            lecturer = problem.lecturers[problem.lecturer_idx_to_id[lecturer_idx]]

            lecturer_loads[lecturer_idx] += scheduled_class.info.teaching_load

            assignment_rows.append(
                {
                    "Chromosome_ID": chromosome_idx,
                    "Class_ID": scheduled_class.info.class_id,
                    "Course_ID": scheduled_class.info.course_id,
                    "Lecturer_ID": lecturer.lecturer_id,
                    "Lecturer_Name": lecturer.name,
                    "Teaching_Load": scheduled_class.info.teaching_load,
                }
            )

        used_loads = lecturer_loads[lecturer_loads > 0]

        summary_rows.append(
            {
                "Chromosome_ID": chromosome_idx,
                "Assigned_Classes": len(chromosome.genes),
                "Unique_Lecturers": int(np.count_nonzero(lecturer_loads)),
                "Min_Load": float(used_loads.min()) if len(used_loads) else 0,
                "Max_Load": float(used_loads.max()) if len(used_loads) else 0,
                "Avg_Load": float(used_loads.mean()) if len(used_loads) else 0,
                "Conflict_Count": conflict_count,
                "Valid": conflict_count == 0,
            }
        )

    with summary_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=summary_rows[0].keys(),
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    with assignments_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=assignment_rows[0].keys(),
        )
        writer.writeheader()
        writer.writerows(assignment_rows)

    print(f"Summary exported: {summary_path}")
    print(f"Assignments exported: {assignments_path}")


def main():
    data_dir = Path("data/processed")
    rng = np.random.default_rng(42)

    problem = load_problem(data_dir)

    population = initialize_population(
        problem,
        population_size=100,
        rng=rng,
    )

    for chromosome in population:
        validate_chromosome(problem, chromosome)

    output_dir = Path("output/initialization")

    export_results(problem, population, output_dir)

    print(f"Population size: {len(population)}")
    print(f"Chromosome length: {problem.number_of_classes}")
    print(f"Gene dtype: {population[0].genes.dtype}")
    print("All chromosomes are valid.")

    export_measurements(
        output_dir="output/initialization",
        population=population,
        problem=problem,
    )


if __name__ == "__main__":
    main()
