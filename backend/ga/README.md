# GA Module – Usage Guide

## 1. Overview

The GA module is responsible for assigning lecturers to scheduled classes using a Genetic Algorithm (GA).

It takes the preprocessed scheduling data, optional fixed assignments, and algorithm configuration as input, then returns the best assignment found.

The module handles lecturer eligibility, timetable conflicts, fixed assignments, fitness evaluation, and optimization internally.

Other modules only need to interact with the GA through its public interfaces.

## 2. Input

### Problem data

The GA loads preprocessed data from the following files:

- `classes.csv`
- `sessions.csv`
- `lecturers.csv`
- `lecturer_courses.csv`
- `courses.csv`

These files are expected to be located in the processed data directory.

### Fixed assignments (optional)

Fixed assignments are used to specify lecturers that must be assigned to particular classes and cannot be changed by the algorithm.

```python
fixed_assignments = {
    10125: "GV001",
    10126: "GV005",
}
```

- Key: `Class_Id`
- Value: `Lecturer_ID`
- Both use external IDs, not internal indices.
- Fixed assignments are validated when building the problem.

## 3. Configuration

The GA can be configured through `GAConfig`.

| Parameter | Default | Description |
|---|---:|---|
| `population_size` | 100 | Number of chromosomes per generation |
| `max_generations` | 200 | Maximum number of generations |
| `elite_count` | 2 | Number of elite chromosomes preserved |
| `tournament_size` | 3 | Tournament selection size |
| `crossover_rate` | 0.8 | Probability of crossover |
| `mutation_rate` | 0.01 | Probability of mutation per gene |
| `max_backtracks` | 10000 | Maximum repair search attempts |
| `random_seed` | 42 | Random seed for reproducibility |
| `target_fitness` | `None` | Optional fitness target for early stopping |
| `patience` | `None` | Optional early stopping patience |
| `min_delta` | 0.000001 | Minimum improvement for early stopping |
| `role_weight` | 0.3 | Weight of role suitability |
| `balance_weight` | 0.7 | Weight of lecturer load balance |

## 4. Usage

```python
from pathlib import Path

from ga.builder import load_problem
from ga.algorithm import run_ga
from ga.models import GAConfig

# Optional fixed assignments
fixed_assignments = {
    10125: "GV001",
    10126: "GV005",
}

# Build the scheduling problem
problem = load_problem(
    data_dir=Path("data/processed"),
    fixed_assignments=fixed_assignments,
)

# Configure the algorithm
config = GAConfig(
    population_size=100,
    max_generations=200,
    random_seed=42,
)

# Run GA
result = run_ga(
    problem=problem,
    config=config,
)
```

If no fixed assignments are required, omit the argument or pass `None`.

## 5. Output

The algorithm returns a `GAResult` containing:

| Field | Description |
|---|---|
| `best_chromosome` | Best lecturer assignment found, represented internally by indices |
| `best_fitness` | Fitness score of the best solution |
| `generations_run` | Number of generations executed |
| `stop_reason` | Reason the algorithm stopped |
| `history` | Statistics recorded for each generation |

### Generation statistics

Each generation contains:

- `generation`: Generation index
- `best_fitness`: Best fitness in the generation
- `mean_fitness`: Average population fitness
- `worst_fitness`: Worst fitness
- `feasible_count`: Number of feasible chromosomes
- `unique_count`: Number of unique chromosomes

## 6. Assignment mapping

Chromosomes use internal lecturer indices. To obtain actual IDs, use the mappings in `GAProblem`.

```python
assignments = []

for class_idx, lecturer_idx in enumerate(result.best_chromosome):
    class_id = problem.class_idx_to_id[class_idx]
    lecturer_id = problem.lecturer_idx_to_id[int(lecturer_idx)]

    assignments.append({
        "class_id": class_id,
        "lecturer_id": lecturer_id,
    })
```

The resulting assignments can be passed to the backend for further processing or converted into API response DTOs.

## 7. Constraints

The GA ensures that:

- Every class is assigned a lecturer.
- Assigned lecturers must be eligible to teach the corresponding course.
- A lecturer cannot be assigned to classes with conflicting timetables.
- Fixed assignments remain unchanged throughout the optimization.

Fixed assignment inputs are validated for unknown IDs, lecturer eligibility, and timetable conflicts.

## 8. Notes

- The GA returns the best solution found, not a guarantee of global optimality.
- Fitness is a relative score used to compare solutions.
- `random_seed` can be used to reproduce runs under the same conditions.
- Internal indices should not be exposed to the frontend or external modules. Use external IDs when exchanging assignment data.
- The GA module is designed to be called as a service; internal operators can be modified without changing how other modules interact with it.
