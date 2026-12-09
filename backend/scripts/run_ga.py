from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

# Allow running this file from the repository root without installing the package.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ga.builder import load_problem
from ga.algorithm import GAConfig, run_ga
from ga.evaluation import evaluate_chromosome


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the lecturer-assignment Genetic Algorithm on processed CSV data."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        required=True,
        help="Directory containing classes.csv, sessions.csv, lecturers.csv, "
        "lecturer_courses.csv, and courses.csv.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/ga_run"),
        help=(
            "Directory for assignments.csv, history.csv, "
            "summary.json, and instrumentation.json."
        ),
    )
    parser.add_argument("--population-size", type=int, default=100)
    parser.add_argument("--generations", type=int, default=200)
    parser.add_argument("--elite-count", type=int, default=2)
    parser.add_argument("--tournament-size", type=int, default=3)
    parser.add_argument("--crossover-rate", type=float, default=0.8)
    parser.add_argument("--mutation-rate", type=float, default=0.01)
    parser.add_argument("--max-backtracks", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--target-fitness", type=float, default=None)
    parser.add_argument("--patience", type=int, default=None)
    parser.add_argument("--min-delta", type=float, default=1e-6)
    parser.add_argument("--role-weight", type=float, default=0.30)
    parser.add_argument("--balance-weight", type=float, default=0.70)
    return parser.parse_args()


def write_history(path: Path, history: tuple) -> None:
    fieldnames = [
        "generation",
        "best_fitness",
        "mean_fitness",
        "worst_fitness",
        "feasible_count",
        "unique_count",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for item in history:
            writer.writerow(asdict(item))


def write_assignments(path: Path, problem, chromosome) -> None:
    fieldnames = [
        "Class_Id",
        "Course_Id",
        "Lecturer_ID",
        "Lecturer_Name",
        "Teaching_Load",
        "Role",
        "Is_Fixed",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for class_idx, lecturer_idx_raw in enumerate(chromosome.genes):
            class_id = problem.class_idx_to_id[class_idx]
            lecturer_id = problem.lecturer_idx_to_id[int(lecturer_idx_raw)]
            scheduled_class = problem.classes[class_id]
            lecturer = problem.lecturers[lecturer_id]
            role_code = int(problem.role_matrix[class_idx, int(lecturer_idx_raw)])
            role_name = {
                1: "MEMBER",
                2: "SECRETARY",
                3: "COORDINATOR",
            }.get(role_code, "UNKNOWN")

            writer.writerow(
                {
                    "Class_Id": class_id,
                    "Course_Id": scheduled_class.info.course_id,
                    "Lecturer_ID": lecturer_id,
                    "Lecturer_Name": lecturer.name,
                    "Teaching_Load": float(problem.teaching_loads[class_idx]),
                    "Role": role_name,
                    "Is_Fixed": class_idx in problem.fixed_assignments,
                }
            )


def write_instrumentation(path: Path, instrumentation) -> dict:
    data = asdict(instrumentation)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    return data


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    required_files = [
        "classes.csv",
        "sessions.csv",
        "lecturers.csv",
        "lecturer_courses.csv",
        "courses.csv",
    ]
    missing = [name for name in required_files if not (args.data_dir / name).is_file()]
    if missing:
        print(
            "ERROR: Missing required input file(s): " + ", ".join(missing),
            file=sys.stderr,
        )
        return 2

    config = GAConfig(
        population_size=args.population_size,
        max_generations=args.generations,
        elite_count=args.elite_count,
        tournament_size=args.tournament_size,
        crossover_rate=args.crossover_rate,
        mutation_rate=args.mutation_rate,
        max_backtracks=args.max_backtracks,
        random_seed=args.seed,
        target_fitness=args.target_fitness,
        patience=args.patience,
        min_delta=args.min_delta,
        role_weight=args.role_weight,
        balance_weight=args.balance_weight,
    )

    print("[1/4] Loading processed data and building GA problem...", flush=True)
    load_started = time.perf_counter()
    problem = load_problem(args.data_dir)
    load_seconds = time.perf_counter() - load_started
    conflict_edges = (
        sum(len(neighbors) for neighbors in problem.conflicts_by_class) // 2
    )

    print(
        f"      Classes: {problem.number_of_classes:,} | "
        f"Lecturers: {problem.number_of_lecturers:,} | "
        f"Conflict edges: {conflict_edges:,}",
        flush=True,
    )
    print(f"      Data loading/build time: {load_seconds:.3f}s", flush=True)

    print("[2/4] Running Genetic Algorithm...", flush=True)
    run_started = time.perf_counter()
    result = run_ga(problem, config)
    run_seconds = time.perf_counter() - run_started

    print("[3/4] Evaluating best solution and writing outputs...", flush=True)
    instrumentation_data = write_instrumentation(
        args.output_dir / "instrumentation.json",
        result.instrumentation,
    )
    metrics = evaluate_chromosome(
        problem,
        result.best_chromosome,
        role_weight=config.role_weight,
        balance_weight=config.balance_weight,
    )
    write_assignments(
        args.output_dir / "assignments.csv", problem, result.best_chromosome
    )
    write_history(args.output_dir / "history.csv", result.history)

    summary = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_dir": str(args.data_dir.resolve()),
        "config": asdict(config),
        "problem": {
            "number_of_classes": problem.number_of_classes,
            "number_of_lecturers": problem.number_of_lecturers,
            "conflict_edges": conflict_edges,
            "fixed_assignments": len(problem.fixed_assignments),
        },
        "result": {
            "best_fitness": result.best_fitness,
            "role_suitability": metrics.role_suitability,
            "load_balance": metrics.load_balance,
            "load_cv": metrics.load_cv,
            "load_hhi": metrics.load_hhi,
            "assigned_lecturers": metrics.assigned_lecturers,
            "unassigned_lecturers": metrics.unassigned_lecturers,
            "is_feasible": metrics.is_feasible,
            "generations_run": result.generations_run,
            "stop_reason": result.stop_reason,
            "history_length": len(result.history),
        },
        "timing_seconds": {
            "load_and_build": load_seconds,
            "ga_run": run_seconds,
            "total": load_seconds + run_seconds,
        },
        "instrumentation": instrumentation_data,
    }
    with (args.output_dir / "summary.json").open("w", encoding="utf-8") as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)

    print("[4/4] Finished.", flush=True)
    print(f"      Best fitness:       {result.best_fitness:.6f}")
    print(f"      Role suitability:  {metrics.role_suitability:.6f}")
    print(f"      Load balance:      {metrics.load_balance:.6f}")
    print(f"      Load CV:           {metrics.load_cv:.6f}")
    print(f"      Load HHI:          {metrics.load_hhi:.6f}")
    print(f"      Active lecturers:  {metrics.assigned_lecturers}")
    print(f"      Generations:       {result.generations_run}")
    print(f"      Stop reason:       {result.stop_reason}")
    print(f"      GA runtime:        {run_seconds:.3f}s")
    print(f"      Outputs:           {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
