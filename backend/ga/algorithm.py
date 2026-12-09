from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
import time
import numpy as np

from ga.instrumentation import GAInstrumentation
from ga.crossover import crossover_population
from ga.evaluation import (
    DEFAULT_BALANCE_WEIGHT,
    DEFAULT_ROLE_WEIGHT,
    evaluate_chromosome,
    validate_chromosome,
)
from ga.initialization import initialize_population
from ga.models import Chromosome, GAProblem
from ga.mutation import mutate_population
from ga.selection import select_elites, select_parents


@dataclass(frozen=True)
class GAConfig:
    """Configuration for one Genetic Algorithm run."""

    population_size: int = 100
    max_generations: int = 200
    elite_count: int = 2
    tournament_size: int = 3
    crossover_rate: float = 0.8
    mutation_rate: float = 0.01
    max_backtracks: int = 10_000
    random_seed: int | None = 42
    target_fitness: float | None = None
    patience: int | None = None
    min_delta: float = 1e-6
    role_weight: float = DEFAULT_ROLE_WEIGHT
    balance_weight: float = DEFAULT_BALANCE_WEIGHT

    def __post_init__(self) -> None:
        if self.population_size < 2:
            raise ValueError("population_size must be at least 2")
        if self.max_generations < 0:
            raise ValueError("max_generations must be non-negative")
        if not 0 <= self.elite_count < self.population_size:
            raise ValueError("elite_count must be in [0, population_size)")
        if not 1 <= self.tournament_size <= self.population_size:
            raise ValueError("tournament_size must be in [1, population_size]")
        if not 0.0 <= self.crossover_rate <= 1.0:
            raise ValueError("crossover_rate must be between 0 and 1")
        if not 0.0 <= self.mutation_rate <= 1.0:
            raise ValueError("mutation_rate must be between 0 and 1")
        if self.max_backtracks <= 0:
            raise ValueError("max_backtracks must be positive")
        if self.target_fitness is not None and not isfinite(self.target_fitness):
            raise ValueError("target_fitness must be finite or None")
        if self.patience is not None and self.patience <= 0:
            raise ValueError("patience must be positive or None")
        if self.min_delta < 0 or not isfinite(self.min_delta):
            raise ValueError("min_delta must be finite and non-negative")
        if self.role_weight < 0 or self.balance_weight < 0:
            raise ValueError("fitness weights must be non-negative")
        if not np.isclose(self.role_weight + self.balance_weight, 1.0):
            raise ValueError("role_weight and balance_weight must sum to 1.0")


@dataclass(frozen=True)
class GenerationStats:
    """Summary metrics for one evaluated generation."""

    generation: int
    best_fitness: float
    mean_fitness: float
    worst_fitness: float
    feasible_count: int
    unique_count: int


@dataclass(frozen=True)
class GAResult:
    """Final result and history from a GA run."""

    best_chromosome: Chromosome
    best_fitness: float
    generations_run: int
    history: tuple[GenerationStats, ...]
    stop_reason: str
    instrumentation: GAInstrumentation


def _clone_chromosome(chromosome: Chromosome) -> Chromosome:
    return Chromosome(genes=chromosome.genes.copy(), fitness=chromosome.fitness)


def _evaluate_population(
    problem: GAProblem,
    population: list[Chromosome],
    config: GAConfig,
    instrumentation: GAInstrumentation | None = None,
) -> None:
    started_at = time.perf_counter()
    for chromosome in population:
        evaluate_chromosome(
            problem,
            chromosome,
            role_weight=config.role_weight,
            balance_weight=config.balance_weight,
        )

    if instrumentation is not None:
        instrumentation.evaluation_time += time.perf_counter() - started_at


def _validate_feasibility(problem: GAProblem, population: list[Chromosome]) -> None:
    if not population:
        raise RuntimeError("GA produced an empty population")

    for index, chromosome in enumerate(population):
        if not validate_chromosome(problem, chromosome):
            raise RuntimeError(
                f"GA produced an infeasible chromosome at population index {index}"
            )


def _validate_evaluated_population(
    problem: GAProblem, population: list[Chromosome]
) -> None:
    _validate_feasibility(problem, population)
    for index, chromosome in enumerate(population):
        if chromosome.fitness is None or not np.isfinite(chromosome.fitness):
            raise RuntimeError(
                f"Chromosome at population index {index} has invalid fitness"
            )


def _generation_stats(
    population: list[Chromosome],
    generation: int,
) -> GenerationStats:
    fitnesses = np.asarray(
        [float(chromosome.fitness) for chromosome in population], dtype=np.float64
    )
    unique_count = len({chromosome.genes.tobytes() for chromosome in population})

    return GenerationStats(
        generation=generation,
        best_fitness=float(fitnesses.max()),
        mean_fitness=float(fitnesses.mean()),
        worst_fitness=float(fitnesses.min()),
        feasible_count=len(population),
        unique_count=unique_count,
    )


def run_ga(problem: GAProblem, config: GAConfig | None = None) -> GAResult:
    """Run the configured GA and return the best feasible assignment found."""
    instrumentation = GAInstrumentation()
    total_started_at = time.perf_counter()
    if config is None:
        config = GAConfig()

    rng = np.random.default_rng(config.random_seed)

    started_at = time.perf_counter()
    population = initialize_population(
        problem,
        population_size=config.population_size,
        rng=rng,
        instrumentation=instrumentation,
    )

    instrumentation.initialization_time += time.perf_counter() - started_at
    # _validate_feasibility(problem, population) sẽ validate trong _validate_evaluated_population
    _evaluate_population(problem, population, config, instrumentation)
    _validate_evaluated_population(problem, population)

    history: list[GenerationStats] = [_generation_stats(population, generation=0)]
    best_chromosome = _clone_chromosome(
        max(population, key=lambda chromosome: float(chromosome.fitness))
    )
    best_fitness = float(best_chromosome.fitness)
    last_improvement_generation = 0

    if config.target_fitness is not None and best_fitness >= config.target_fitness:
        instrumentation.total_time = time.perf_counter() - total_started_at
        return GAResult(
            best_chromosome=_clone_chromosome(best_chromosome),
            best_fitness=best_fitness,
            generations_run=0,
            history=tuple(history),
            stop_reason="target_fitness",
            instrumentation=instrumentation,
        )

    generations_run = 0
    stop_reason = "max_generations"

    for generation in range(1, config.max_generations + 1):
        started_at = time.perf_counter()
        elites = select_elites(population, config.elite_count)
        parent_count = config.population_size - config.elite_count
        parents = select_parents(
            population,
            parent_count=parent_count,
            tournament_size=config.tournament_size,
            rng=rng,
        )
        instrumentation.selection_time += time.perf_counter() - started_at

        started_at = time.perf_counter()
        offspring = crossover_population(
            problem,
            parents,
            crossover_rate=config.crossover_rate,
            rng=rng,
            max_backtracks=config.max_backtracks,
            instrumentation=instrumentation,
        )

        instrumentation.crossover_time += time.perf_counter() - started_at

        started_at = time.perf_counter()
        offspring = mutate_population(
            problem,
            offspring,
            mutation_rate=config.mutation_rate,
            rng=rng,
            max_backtracks=config.max_backtracks,
            instrumentation=instrumentation,
        )
        instrumentation.mutation_time += time.perf_counter() - started_at

        _validate_feasibility(problem, offspring)
        _evaluate_population(problem, offspring, config, instrumentation)
        _validate_evaluated_population(problem, offspring)

        population = elites + offspring
        if len(population) != config.population_size:
            raise RuntimeError(
                "Population size changed during evolution: "
                f"expected {config.population_size}, got {len(population)}"
            )
        _validate_evaluated_population(problem, population)

        stats = _generation_stats(population, generation)
        history.append(stats)
        generations_run = generation

        generation_best = max(
            population, key=lambda chromosome: float(chromosome.fitness)
        )
        previous_best_fitness = best_fitness

        # Always retain the numerically best solution, even when its gain is
        # smaller than min_delta. min_delta only controls patience resetting.
        if stats.best_fitness > best_fitness:
            best_fitness = stats.best_fitness
            best_chromosome = _clone_chromosome(generation_best)

        if stats.best_fitness > previous_best_fitness + config.min_delta:
            last_improvement_generation = generation

        if config.target_fitness is not None and best_fitness >= config.target_fitness:
            stop_reason = "target_fitness"
            break

        if (
            config.patience is not None
            and generation - last_improvement_generation >= config.patience
        ):
            stop_reason = "patience"
            break

    instrumentation.total_time = time.perf_counter() - total_started_at
    return GAResult(
        best_chromosome=_clone_chromosome(best_chromosome),
        best_fitness=best_fitness,
        generations_run=generations_run,
        history=tuple(history),
        stop_reason=stop_reason,
        instrumentation=instrumentation,
    )
