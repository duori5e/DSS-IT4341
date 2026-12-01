from dataclasses import dataclass

import numpy as np

from ga.models import Chromosome, GAProblem, LecturerCourseRole


# Initial heuristic preference weights; these are not measured teaching quality.
ROLE_PREFERENCE: dict[int, float] = {
    int(LecturerCourseRole.MEMBER): 0.4,
    int(LecturerCourseRole.SECRETARY): 0.7,
    int(LecturerCourseRole.COORDINATOR): 1.0,
}
ROLE_MIN_SCORE = min(ROLE_PREFERENCE.values())
ROLE_MAX_SCORE = max(ROLE_PREFERENCE.values())

DEFAULT_ROLE_WEIGHT = 0.30
DEFAULT_BALANCE_WEIGHT = 0.70


@dataclass(frozen=True)
class FitnessResult:
    """Fitness score and diagnostic metrics for one chromosome."""

    fitness: float
    role_suitability: float
    load_balance: float
    load_cv: float
    load_hhi: float
    assigned_lecturers: int
    unassigned_lecturers: int
    is_feasible: bool


def validate_chromosome(problem: GAProblem, chromosome: Chromosome) -> bool:
    """Check eligibility, fixed assignments, and timetable-conflict constraints."""
    genes = chromosome.genes
    n_classes = problem.number_of_classes
    n_lecturers = problem.number_of_lecturers

    if genes.shape != (n_classes,) or not np.issubdtype(genes.dtype, np.integer):
        return False
    if np.any(genes < 0) or np.any(genes >= n_lecturers):
        return False
    if problem.role_matrix.shape != (n_classes, n_lecturers):
        return False
    if not np.all(np.isin(problem.role_matrix, [0, 1, 2, 3])):
        return False
    if problem.teaching_loads.shape != (n_classes,):
        return False
    if not np.all(np.isfinite(problem.teaching_loads)):
        return False
    if np.any(problem.teaching_loads < 0):
        return False
    if len(problem.conflicts_by_class) != n_classes:
        return False

    # Every class must be assigned to a lecturer with a nonzero role code.
    class_indices = np.arange(n_classes)
    assigned_roles = problem.role_matrix[class_indices, genes.astype(np.intp)]
    if np.any(assigned_roles == LecturerCourseRole.INELIGIBLE):
        return False

    # Fixed assignments must remain unchanged.
    for class_idx, lecturer_idx in problem.fixed_assignments.items():
        if not (0 <= class_idx < n_classes and 0 <= lecturer_idx < n_lecturers):
            return False
        if int(genes[class_idx]) != lecturer_idx:
            return False

    # A lecturer cannot teach two classes that conflict in the timetable.
    for class_idx, neighbors in enumerate(problem.conflicts_by_class):
        lecturer_idx = int(genes[class_idx])
        for neighbor_idx in neighbors:
            if neighbor_idx > class_idx and int(genes[neighbor_idx]) == lecturer_idx:
                return False

    return True



def calculate_role_suitability(
    problem: GAProblem,
    chromosome: Chromosome,
) -> float:
    """Return load-weighted normalized Role Suitability in [0, 1]."""
    assigned_roles = problem.role_matrix[
        np.arange(problem.number_of_classes), chromosome.genes.astype(np.intp)
    ]

    try:
        raw_scores = np.asarray(
            [ROLE_PREFERENCE[int(role)] for role in assigned_roles],
            dtype=np.float64,
        )
    except KeyError as exc:
        raise ValueError(f"Unknown role code: {exc.args[0]}") from exc



    loads = np.asarray(problem.teaching_loads, dtype=np.float64)
    total_load = float(loads.sum())

    if total_load > 0:
        average_raw_score = float(np.dot(raw_scores, loads) / total_load)
    else:
        # If all class loads are zero, use an unweighted class average.
        average_raw_score = float(raw_scores.mean()) if raw_scores.size else 0.0



    if ROLE_MAX_SCORE == ROLE_MIN_SCORE:
        return 1.0

    normalized = (average_raw_score - ROLE_MIN_SCORE) / (
        ROLE_MAX_SCORE - ROLE_MIN_SCORE
    )
    return float(np.clip(normalized, 0.0, 1.0))



def calculate_load_balance(
    problem: GAProblem,
    chromosome: Chromosome,
) -> tuple[float, float, float]:
    """Return (balance score, load CV, load HHI).



    Only lecturers with positive assigned load are used in CV and HHI.
    Raw HHI is used so an evenly distributed solution across more lecturers
    receives a higher concentration score than one using fewer lecturers.
    """
    lecturer_loads = np.zeros(problem.number_of_lecturers, dtype=np.float64)
    np.add.at(
        lecturer_loads,
        chromosome.genes.astype(np.intp),
        np.asarray(problem.teaching_loads, dtype=np.float64),
    )

    active_loads = lecturer_loads[lecturer_loads > 0]
    if active_loads.size == 0:
        return 0.0, 0.0, 1.0

    mean_load = float(active_loads.mean())
    std_load = float(active_loads.std(ddof=0))
    cv = std_load / mean_load if mean_load > 0 else 0.0

    total_load = float(active_loads.sum())
    proportions = active_loads / total_load
    hhi = float(np.square(proportions).sum())

    cv_score = 1.0 / (1.0 + cv)
    concentration_score = 1.0 - hhi
    balance_score = 0.5 * cv_score + 0.5 * concentration_score

    return (
        float(np.clip(balance_score, 0.0, 1.0)),
        float(cv),
        float(hhi),
    )


def evaluate_chromosome(
    problem: GAProblem,
    chromosome: Chromosome,
    role_weight: float = DEFAULT_ROLE_WEIGHT,
    balance_weight: float = DEFAULT_BALANCE_WEIGHT,
) -> FitnessResult:
    """Evaluate a chromosome, store its fitness, and return detailed metrics.



    Invalid chromosomes receive negative infinity so selection cannot rank them
    above feasible candidates. Hard constraints currently include eligibility,
    fixed assignments, and timetable conflicts.
    """
    if role_weight < 0 or balance_weight < 0:
        raise ValueError("Fitness weights must be non-negative")
    if not np.isclose(role_weight + balance_weight, 1.0):
        raise ValueError("role_weight and balance_weight must sum to 1.0")



    feasible = validate_chromosome(problem, chromosome)

    assigned_mask = np.zeros(problem.number_of_lecturers, dtype=bool)
    if chromosome.genes.shape == (problem.number_of_classes,) and np.issubdtype(
        chromosome.genes.dtype, np.integer
    ):
        valid_gene_mask = (chromosome.genes >= 0) & (
            chromosome.genes < problem.number_of_lecturers
        )
        assigned_mask[chromosome.genes[valid_gene_mask].astype(np.intp)] = True

    assigned_count = int(assigned_mask.sum())
    unassigned_count = problem.number_of_lecturers - assigned_count

    if not feasible:
        chromosome.fitness = float("-inf")
        return FitnessResult(
            fitness=float("-inf"),
            role_suitability=0.0,
            load_balance=0.0,
            load_cv=float("inf"),
            load_hhi=1.0,
            assigned_lecturers=assigned_count,
            unassigned_lecturers=unassigned_count,
            is_feasible=False,
        )



    role_score = calculate_role_suitability(problem, chromosome)
    balance_score, load_cv, load_hhi = calculate_load_balance(problem, chromosome)
    fitness = role_weight * role_score + balance_weight * balance_score
    chromosome.fitness = float(fitness)



    return FitnessResult(
        fitness=float(fitness),
        role_suitability=role_score,
        load_balance=balance_score,
        load_cv=load_cv,
        load_hhi=load_hhi,
        assigned_lecturers=assigned_count,
        unassigned_lecturers=unassigned_count,
        is_feasible=True,
    )
