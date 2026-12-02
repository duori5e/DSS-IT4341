import numpy as np

from ga.models import GAProblem, Chromosome


def _has_conflict(
    problem: GAProblem,
    class_idx: int,
    lecturer_idx: int,
    assignments: list[int],
) -> bool:
    for neighbor_idx in problem.conflicts_by_class[class_idx]:
        if assignments[neighbor_idx] == lecturer_idx:
            return True

    return False


def repair_chromosome(
    problem: GAProblem,
    chromosome: Chromosome,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
) -> bool:
    """
    Repair a chromosome using constrained-first backtracking.

    Fixed assignments are immutable.
    Returns False if no valid assignment is found within the search limit.
    The original chromosome is unchanged when repair fails.
    """
    if rng is None:
        rng = np.random.default_rng()

    if max_backtracks <= 0:
        raise ValueError("max_backtracks must be positive")

    number_of_classes = problem.number_of_classes

    if chromosome.genes.shape != (number_of_classes,):
        raise ValueError("Invalid chromosome length")

    candidates = problem.candidates_by_class

    if len(candidates) != number_of_classes:
        raise ValueError("Invalid candidates_by_class length")

    candidate_sets = [set(items) for items in candidates]

    for class_idx, lecturer_candidates in enumerate(candidates):
        for lecturer_idx in lecturer_candidates:
            if not 0 <= lecturer_idx < problem.number_of_lecturers:
                raise ValueError(
                    f"Invalid lecturer index {lecturer_idx} "
                    f"for class index {class_idx}"
                )

    # -1 means that the class has not been assigned.
    assignments = [-1] * number_of_classes

    # Apply fixed assignments first.
    for class_idx, lecturer_idx in problem.fixed_assignments.items():
        if not 0 <= class_idx < number_of_classes:
            raise ValueError(f"Invalid fixed class index: {class_idx}")

        if not 0 <= lecturer_idx < problem.number_of_lecturers:
            raise ValueError(f"Invalid fixed lecturer index: {lecturer_idx}")

        if lecturer_idx not in candidate_sets[class_idx]:
            return False

        assignments[class_idx] = lecturer_idx

    # Fixed assignments must not conflict with each other.
    for class_idx, lecturer_idx in problem.fixed_assignments.items():
        if _has_conflict(
            problem,
            class_idx,
            lecturer_idx,
            assignments,
        ):
            return False

    # Prioritize classes with fewer candidates.
    # Classes with more conflicts are prioritized when candidate counts tie.
    class_order = [
        idx for idx in range(number_of_classes) if idx not in problem.fixed_assignments
    ]

    rng.shuffle(class_order)
    class_order.sort(
        key=lambda idx: (
            len(candidates[idx]),
            -len(problem.conflicts_by_class[idx]),
        )
    )

    search_attempts = 0

    def backtrack(position: int) -> bool:
        nonlocal search_attempts

        if position == len(class_order):
            return True

        class_idx = class_order[position]
        lecturer_candidates = candidates[class_idx]

        # Shuffle candidates to retain population diversity.
        shuffled_candidates = [int(idx) for idx in rng.permutation(lecturer_candidates)]

        # Prefer the chromosome's existing assignment when possible.
        current_lecturer = int(chromosome.genes[class_idx])

        if current_lecturer in candidate_sets[class_idx]:
            shuffled_candidates.remove(current_lecturer)
            shuffled_candidates.insert(0, current_lecturer)

        for lecturer_idx in shuffled_candidates:
            search_attempts += 1

            if search_attempts > max_backtracks:
                return False

            if _has_conflict(
                problem,
                class_idx,
                lecturer_idx,
                assignments,
            ):
                continue

            assignments[class_idx] = lecturer_idx

            if backtrack(position + 1):
                return True

            assignments[class_idx] = -1

        return False

    if not backtrack(0):
        return False

    chromosome.genes[:] = np.asarray(assignments, dtype=np.int16)
    chromosome.fitness = None

    return True
