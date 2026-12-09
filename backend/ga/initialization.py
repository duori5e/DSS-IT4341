import time

import numpy as np

from ga.models import GAProblem, Chromosome
from ga.repair import repair_chromosome
from ga.instrumentation import GAInstrumentation


def create_chromosome(
    problem: GAProblem,
    rng: np.random.Generator | None = None,
    instrumentation: GAInstrumentation | None = None,
) -> Chromosome:
    if rng is None:
        rng = np.random.default_rng()

    number_of_classes = problem.number_of_classes

    genes = np.full(
        number_of_classes,
        -1,
        dtype=np.int16,
    )

    # Apply fixed assignments first.
    for class_idx, lecturer_idx in problem.fixed_assignments.items():
        genes[class_idx] = lecturer_idx

    # Randomize ties while prioritizing classes with fewer candidates.
    class_order = [
        idx for idx in range(number_of_classes) if idx not in problem.fixed_assignments
    ]

    rng.shuffle(class_order)
    class_order.sort(
        key=lambda idx: (
            len(problem.candidates_by_class[idx]),
            -len(problem.conflicts_by_class[idx]),
        )
    )

    # Greedy sequential assignment.
    for class_idx in class_order:
        available_candidates = []

        for lecturer_idx in problem.candidates_by_class[class_idx]:
            has_conflict = False

            for neighbor_idx in problem.conflicts_by_class[class_idx]:
                if genes[neighbor_idx] == lecturer_idx:
                    has_conflict = True
                    break

            if not has_conflict:
                available_candidates.append(lecturer_idx)

        if available_candidates:
            selected_idx = int(rng.integers(len(available_candidates)))
            genes[class_idx] = available_candidates[selected_idx]

    chromosome = Chromosome(
        genes=genes,
        fitness=None,
    )

    # Complete or repair the partial assignment.
    start_time = time.perf_counter()
    if instrumentation is not None:
        instrumentation.initialization_repair_calls += 1
    try:
        if not repair_chromosome(
            problem, chromosome, rng, instrumentation=instrumentation
        ):
            raise RuntimeError(
                "Failed to initialize a valid chromosome. "
                "No valid assignment was found within the repair search limit."
            )
    finally:
        if instrumentation is not None:
            instrumentation.initialization_repair_time += (
                time.perf_counter() - start_time
            )

    return chromosome


def initialize_population(
    problem: GAProblem,
    population_size: int,
    rng: np.random.Generator | None = None,
    instrumentation: GAInstrumentation | None = None,
) -> list[Chromosome]:
    if population_size <= 0:
        raise ValueError("population_size must be positive")

    if rng is None:
        rng = np.random.default_rng()

    population = []

    for _ in range(population_size):
        chromosome = create_chromosome(problem, rng, instrumentation=instrumentation)
        population.append(chromosome)

    return population
