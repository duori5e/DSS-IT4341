from __future__ import annotations

import numpy as np

from ga.models import Chromosome


def _validate_population(population: list[Chromosome]) -> None:
    if not population:
        raise ValueError("population must not be empty")

    for index, chromosome in enumerate(population):
        if chromosome.fitness is None:
            raise ValueError(f"Chromosome at index {index} has not been evaluated")
        if np.isnan(chromosome.fitness):
            raise ValueError(f"Chromosome at index {index} has NaN fitness")


def clone_chromosome(chromosome: Chromosome) -> Chromosome:
    """Create an independent copy of a chromosome, preserving its fitness."""
    return Chromosome(genes=chromosome.genes.copy(), fitness=chromosome.fitness)



def select_elites(
    population: list[Chromosome],
    elite_count: int,
) -> list[Chromosome]:
    """Return copies of the highest-fitness chromosomes (elitism)."""
    _validate_population(population)



    if not 0 <= elite_count <= len(population):
        raise ValueError("elite_count must be between 0 and population size")

    ranked = sorted(population, key=lambda chromosome: chromosome.fitness, reverse=True)
    return [clone_chromosome(chromosome) for chromosome in ranked[:elite_count]]



def tournament_selection(
    population: list[Chromosome],
    tournament_size: int = 3,
    rng: np.random.Generator | None = None,
) -> Chromosome:
    """Select one parent using tournament selection.



    Sample tournament_size distinct individuals from the population, then
    return a copy of the highest-fitness individual. Winners can be selected
    repeatedly across separate tournaments.
    """
    _validate_population(population)



    if not 1 <= tournament_size <= len(population):
        raise ValueError("tournament_size must be between 1 and population size")



    if rng is None:
        rng = np.random.default_rng()

    contestants = rng.choice(len(population), size=tournament_size, replace=False)
    winner_idx = max(contestants, key=lambda idx: population[int(idx)].fitness)
    return clone_chromosome(population[int(winner_idx)])



def select_parents(
    population: list[Chromosome],
    parent_count: int,
    tournament_size: int = 3,
    rng: np.random.Generator | None = None,
) -> list[Chromosome]:
    """Select parent_count parents through independent tournaments.



    The same chromosome may win more than one tournament.
    """
    _validate_population(population)



    if parent_count < 0:
        raise ValueError("parent_count must be non-negative")

    if rng is None:
        rng = np.random.default_rng()

    return [
        tournament_selection(population, tournament_size, rng)
        for _ in range(parent_count)
    ]
