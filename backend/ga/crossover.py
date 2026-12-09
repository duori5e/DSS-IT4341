from __future__ import annotations
import time

import numpy as np

from ga.instrumentation import GAInstrumentation
from ga.evaluation import validate_chromosome
from ga.models import Chromosome, GAProblem
from ga.repair import repair_chromosome


def _clone_as_offspring(chromosome: Chromosome) -> Chromosome:
    """Clone genes into a new offspring whose fitness must be recalculated."""
    return Chromosome(genes=chromosome.genes.copy(), fitness=None)


def _validate_parent(problem: GAProblem, parent: Chromosome, name: str) -> None:
    if not validate_chromosome(problem, parent):
        raise ValueError(f"{name} is not a feasible chromosome")


def _repair_or_fallback(
    problem: GAProblem,
    offspring: Chromosome,
    fallback_parent: Chromosome,
    rng: np.random.Generator,
    max_backtracks: int,
    instrumentation: GAInstrumentation | None = None,
) -> Chromosome:
    """Repair offspring; return a valid parent clone if repair cannot succeed."""
    start_time = time.perf_counter()

    if instrumentation is not None:
        instrumentation.crossover_repair_calls += 1

    try:
        success = repair_chromosome(
            problem,
            offspring,
            rng=rng,
            max_backtracks=max_backtracks,
            instrumentation=instrumentation,
        )
    finally:
        if instrumentation is not None:
            instrumentation.crossover_repair_time += time.perf_counter() - start_time

    if success:
        return offspring

    if instrumentation is not None:
        instrumentation.crossover_fallbacks += 1

    return _clone_as_offspring(fallback_parent)


def uniform_crossover(
    problem: GAProblem,
    parent1: Chromosome,
    parent2: Chromosome,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
    instrumentation: GAInstrumentation | None = None,
) -> tuple[Chromosome, Chromosome]:
    """Create two children using complementary uniform masks, then repair them.

    Each gene independently inherits from either parent with probability 0.5.
    Fixed assignments are enforced by repair. If repair fails for a child,
    that child falls back to a clone of its corresponding parent.
    """
    if max_backtracks <= 0:
        raise ValueError("max_backtracks must be positive")

    # Bỏ validate vì chromosome đã được validate trước khi gọi hàm uniform_crossover
    # _validate_parent(problem, parent1, "parent1")
    # _validate_parent(problem, parent2, "parent2")

    if rng is None:
        rng = np.random.default_rng()

    mask = rng.random(problem.number_of_classes) < 0.5
    child1_genes = np.where(mask, parent1.genes, parent2.genes).astype(np.int16)
    child2_genes = np.where(mask, parent2.genes, parent1.genes).astype(np.int16)

    child1 = Chromosome(genes=child1_genes, fitness=None)
    child2 = Chromosome(genes=child2_genes, fitness=None)

    child1 = _repair_or_fallback(
        problem, child1, parent1, rng, max_backtracks, instrumentation
    )
    child2 = _repair_or_fallback(
        problem, child2, parent2, rng, max_backtracks, instrumentation
    )

    return child1, child2


def crossover_population(
    problem: GAProblem,
    parents: list[Chromosome],
    crossover_rate: float = 0.8,
    rng: np.random.Generator | None = None,
    max_backtracks: int = 10_000,
    instrumentation: GAInstrumentation | None = None,
) -> list[Chromosome]:
    """Generate offspring from sequential parent pairs.

    Crossover is attempted per pair with the configured probability. When
    crossover is skipped, parents are cloned. An unpaired final parent is
    cloned directly. All returned offspring have fitness=None.
    """
    if not 0.0 <= crossover_rate <= 1.0:
        raise ValueError("crossover_rate must be between 0 and 1")
    if max_backtracks <= 0:
        raise ValueError("max_backtracks must be positive")

    if rng is None:
        rng = np.random.default_rng()

    for index, parent in enumerate(parents):
        _validate_parent(problem, parent, f"parent at index {index}")

    offspring: list[Chromosome] = []
    pair_start = 0

    while pair_start + 1 < len(parents):
        parent1 = parents[pair_start]
        parent2 = parents[pair_start + 1]

        if rng.random() < crossover_rate:
            if instrumentation is not None:
                instrumentation.crossover_pairs_attempted += 1
            child1, child2 = uniform_crossover(
                problem,
                parent1,
                parent2,
                rng=rng,
                max_backtracks=max_backtracks,
                instrumentation=instrumentation,
            )
        else:
            if instrumentation is not None:
                instrumentation.crossover_pairs_skipped += 1
            child1 = _clone_as_offspring(parent1)
            child2 = _clone_as_offspring(parent2)

        offspring.extend((child1, child2))
        pair_start += 2

    if pair_start < len(parents):
        offspring.append(_clone_as_offspring(parents[pair_start]))

    return offspring
