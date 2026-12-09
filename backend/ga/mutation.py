from __future__ import annotations
import time

import numpy as np

from ga.instrumentation import GAInstrumentation
from ga.evaluation import validate_chromosome
from ga.models import Chromosome, GAProblem
from ga.repair import repair_chromosome


def _clone_as_offspring(chromosome: Chromosome) -> Chromosome:
    """Clone a chromosome without carrying over its previous fitness."""
    return Chromosome(genes=chromosome.genes.copy(), fitness=None)


def _validate_parent(problem: GAProblem, chromosome: Chromosome) -> None:
    if not validate_chromosome(problem, chromosome):
        raise ValueError("chromosome must be feasible before mutation")


def mutate_chromosome(
    problem: GAProblem,
    chromosome: Chromosome,
    mutation_rate: float = 0.01,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
    instrumentation: GAInstrumentation | None = None,
) -> Chromosome:
    """Mutate genes independently, then repair any timetable conflicts.

    ``mutation_rate`` is the per-gene probability of attempting a mutation.
    Fixed assignments are never mutated. A mutation selects a different
    eligible lecturer for the class. If repair cannot produce a feasible
    chromosome within ``max_backtracks``, an unchanged clone is returned.
    The input chromosome is never modified.
    """
    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("mutation_rate must be between 0 and 1")
    if max_backtracks <= 0:
        raise ValueError("max_backtracks must be positive")

    # Bỏ validate vì chromosome đã được validate trước khi gọi hàm mutate_chromosome
    # _validate_parent(problem, chromosome)

    if rng is None:
        rng = np.random.default_rng()

    mutated = _clone_as_offspring(chromosome)

    for class_idx in range(problem.number_of_classes):
        if class_idx in problem.fixed_assignments:
            continue
        if rng.random() >= mutation_rate:
            continue

        if instrumentation is not None:
            instrumentation.mutation_gene_trials += 1

        current_lecturer = int(mutated.genes[class_idx])
        candidates = problem.candidates_by_class[class_idx]
        candidate_count = len(candidates)

        if candidate_count <= 1:
            if instrumentation is not None:
                instrumentation.mutation_gene_without_alternative += 1
            continue

        current_position = candidates.index(current_lecturer)

        selected_position = int(rng.integers(candidate_count - 1))

        if selected_position >= current_position:
            selected_position += 1

        mutated.genes[class_idx] = candidates[selected_position]

        if instrumentation is not None:
            instrumentation.mutation_gene_changes += 1

    # No gene changed: return a clone with fitness invalidated.
    if np.array_equal(mutated.genes, chromosome.genes):
        if instrumentation is not None:
            instrumentation.mutation_noop_chromosomes += 1
        return mutated

    start_time = time.perf_counter()
    if instrumentation is not None:
        instrumentation.mutation_repair_calls += 1

    try:
        success = repair_chromosome(
            problem,
            mutated,
            rng=rng,
            max_backtracks=max_backtracks,
            instrumentation=instrumentation,
        ) and validate_chromosome(problem, mutated)
    finally:
        if instrumentation is not None:
            instrumentation.mutation_repair_time += time.perf_counter() - start_time

    if success:
        return mutated

    # Preserve feasibility and avoid modifying the input on repair failure.
    if instrumentation is not None:
        instrumentation.mutation_fallbacks += 1

    return _clone_as_offspring(chromosome)


def mutate_population(
    problem: GAProblem,
    population: list[Chromosome],
    mutation_rate: float = 0.01,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
    instrumentation: GAInstrumentation | None = None,
) -> list[Chromosome]:
    """Apply per-gene mutation independently to every chromosome.

    Returns a new list; neither the input list nor its chromosomes are
    modified. Every returned chromosome has ``fitness=None`` because the
    population must be evaluated again after variation.
    """
    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("mutation_rate must be between 0 and 1")
    if max_backtracks <= 0:
        raise ValueError("max_backtracks must be positive")

    if rng is None:
        rng = np.random.default_rng()

    return [
        mutate_chromosome(
            problem,
            chromosome,
            mutation_rate=mutation_rate,
            rng=rng,
            max_backtracks=max_backtracks,
            instrumentation=instrumentation,
        )
        for chromosome in population
    ]
