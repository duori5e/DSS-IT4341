from __future__ import annotations

import numpy as np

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

    _validate_parent(problem, chromosome)

    if rng is None:
        rng = np.random.default_rng()

    mutated = _clone_as_offspring(chromosome)
    fixed_class_indices = set(problem.fixed_assignments)

    for class_idx in range(problem.number_of_classes):
        if class_idx in fixed_class_indices:
            continue
        if rng.random() >= mutation_rate:
            continue

        current_lecturer = int(mutated.genes[class_idx])
        alternatives = [
            int(lecturer_idx)
            for lecturer_idx in problem.candidates_by_class[class_idx]
            if int(lecturer_idx) != current_lecturer
        ]

        # A class with only one eligible lecturer cannot be mutated.
        if not alternatives:
            continue

        selected_idx = int(rng.integers(len(alternatives)))
        mutated.genes[class_idx] = alternatives[selected_idx]

    # No gene changed: return a clone with fitness invalidated.
    if np.array_equal(mutated.genes, chromosome.genes):
        return mutated

    if repair_chromosome(
        problem,
        mutated,
        rng=rng,
        max_backtracks=max_backtracks,
    ) and validate_chromosome(problem, mutated):
        return mutated

    # Preserve feasibility and avoid modifying the input on repair failure.
    return _clone_as_offspring(chromosome)


def mutate_population(
    problem: GAProblem,
    population: list[Chromosome],
    mutation_rate: float = 0.01,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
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
        )
        for chromosome in population
    ]
