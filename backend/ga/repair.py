import numpy as np
import time

from ga.models import GAProblem, Chromosome
from ga.instrumentation import GAInstrumentation


def _is_candidate(
    class_idx: int,
    lecturer_idx: int,
    candidate_masks: tuple[int, ...],
) -> bool:
    return bool(candidate_masks[class_idx] & (1 << lecturer_idx))


def _has_conflict(
    class_idx: int,
    lecturer_idx: int,
    conflict_masks: tuple[int, ...],
    assigned_masks: list[int],
    instrumentation: GAInstrumentation | None = None,
) -> bool:
    started_at = time.perf_counter() if instrumentation is not None else 0.0

    try:
        if instrumentation is not None:
            instrumentation.repair_conflict_checks += 1

        conflicting_assignments = (
            conflict_masks[class_idx] & assigned_masks[lecturer_idx]
        )

        has_conflict = bool(conflicting_assignments)

        if has_conflict and instrumentation is not None:
            instrumentation.repair_conflicts_detected += 1

        return has_conflict

    finally:
        if instrumentation is not None:
            instrumentation.repair_conflict_check_time += (
                time.perf_counter() - started_at
            )


def repair_chromosome(
    problem: GAProblem,
    chromosome: Chromosome,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
    instrumentation: GAInstrumentation | None = None,
) -> bool:
    """
    Repair a chromosome using constrained-first backtracking.

    Fixed assignments are immutable.
    Returns False if no valid assignment is found within the search limit.
    The original chromosome is unchanged when repair fails.
    """
    started_at = time.perf_counter()

    if instrumentation is not None:
        instrumentation.repair_calls += 1

    success = False
    search_attempts = 0
    backtrack_nodes = 0

    original_genes = chromosome.genes.copy()

    try:
        # --------------------------------------------------
        # 1. Input validation
        # --------------------------------------------------
        phase_started_at = time.perf_counter()

        try:
            if rng is None:
                rng = np.random.default_rng()

            if max_backtracks <= 0:
                raise ValueError("max_backtracks must be positive")

            number_of_classes = problem.number_of_classes

            if chromosome.genes.shape != (number_of_classes,):
                raise ValueError("Invalid chromosome length")

            candidates = problem.candidates_by_class

        finally:
            if instrumentation is not None:
                instrumentation.repair_validation_time += (
                    time.perf_counter() - phase_started_at
                )

        # --------------------------------------------------
        # 3. Fixed assignment setup
        # --------------------------------------------------
        phase_started_at = time.perf_counter()

        try:
            assignments = [-1] * number_of_classes

            # Bitmask of currently assigned classes per lecturer.
            assigned_masks = [0] * problem.number_of_lecturers

            for class_idx, lecturer_idx in problem.fixed_assignments.items():
                assignments[class_idx] = lecturer_idx
                assigned_masks[lecturer_idx] |= 1 << class_idx

        finally:
            if instrumentation is not None:
                instrumentation.repair_fixed_assignment_time += (
                    time.perf_counter() - phase_started_at
                )

        # --------------------------------------------------
        # 4. Class ordering
        # --------------------------------------------------
        phase_started_at = time.perf_counter()

        try:
            class_order = [
                idx
                for idx in range(number_of_classes)
                if idx not in problem.fixed_assignments
            ]

            rng.shuffle(class_order)
            class_order.sort(
                key=lambda idx: (
                    len(candidates[idx]),
                    -len(problem.conflicts_by_class[idx]),
                )
            )
        finally:
            if instrumentation is not None:
                instrumentation.repair_class_ordering_time += (
                    time.perf_counter() - phase_started_at
                )

        # --------------------------------------------------
        # 5. Backtracking
        # --------------------------------------------------
        def backtrack(position: int) -> bool:
            nonlocal search_attempts, backtrack_nodes

            backtrack_nodes += 1

            if position == len(class_order):
                return True

            class_idx = class_order[position]

            current_lecturer = int(chromosome.genes[class_idx])
            class_bit = 1 << class_idx

            if 0 <= current_lecturer < problem.number_of_lecturers and _is_candidate(
                class_idx,
                current_lecturer,
                problem.candidate_masks,
            ):
                search_attempts += 1

                if search_attempts > max_backtracks:
                    return False

                if not _has_conflict(
                    class_idx,
                    current_lecturer,
                    problem.conflict_masks,
                    assigned_masks,
                    instrumentation,
                ):
                    assignments[class_idx] = current_lecturer
                    assigned_masks[current_lecturer] |= class_bit

                    if backtrack(position + 1):
                        return True

                    # Backtrack.
                    assigned_masks[current_lecturer] &= ~class_bit
                    assignments[class_idx] = -1

            # Generate randomized alternatives only when necessary.
            lecturer_candidates = candidates[class_idx]
            candidate_permutation_start = time.perf_counter()

            try:
                alternative_candidates = [
                    int(idx) for idx in lecturer_candidates if idx != current_lecturer
                ]

                rng.shuffle(alternative_candidates)

            finally:
                if instrumentation is not None:
                    instrumentation.repair_candidate_permutation_time += (
                        time.perf_counter() - candidate_permutation_start
                    )

            for lecturer_idx in alternative_candidates:
                search_attempts += 1

                if search_attempts > max_backtracks:
                    return False

                if _has_conflict(
                    class_idx,
                    lecturer_idx,
                    problem.conflict_masks,
                    assigned_masks,
                    instrumentation,
                ):
                    continue

                assignments[class_idx] = lecturer_idx
                assigned_masks[lecturer_idx] |= class_bit

                if backtrack(position + 1):
                    return True

                # Backtrack.
                assigned_masks[lecturer_idx] &= ~class_bit
                assignments[class_idx] = -1

            return False

        phase_started_at = time.perf_counter()

        try:
            repaired = backtrack(0)
        finally:
            if instrumentation is not None:
                instrumentation.repair_backtracking_time += (
                    time.perf_counter() - phase_started_at
                )

        if not repaired:
            return False

        # --------------------------------------------------
        # 6. Result application
        # --------------------------------------------------
        phase_started_at = time.perf_counter()

        try:
            chromosome.genes[:] = np.asarray(
                assignments,
                dtype=np.int16,
            )
            chromosome.fitness = None
        finally:
            if instrumentation is not None:
                instrumentation.repair_result_application_time += (
                    time.perf_counter() - phase_started_at
                )

        success = True
        return True

    except Exception:
        if instrumentation is not None:
            instrumentation.repair_errors += 1
        raise

    finally:
        if instrumentation is not None:
            instrumentation.repair_search_attempts += search_attempts
            instrumentation.repair_backtrack_nodes += backtrack_nodes

            if success:
                instrumentation.repair_successes += 1
                instrumentation.repair_changed_genes += int(
                    np.count_nonzero(chromosome.genes != original_genes)
                )
            else:
                instrumentation.repair_failures += 1

            instrumentation.repair_time += time.perf_counter() - started_at
