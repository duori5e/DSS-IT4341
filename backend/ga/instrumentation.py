from dataclasses import dataclass


@dataclass
class GAInstrumentation:
    # Phase timings (seconds)
    initialization_time: float = 0.0
    selection_time: float = 0.0
    crossover_time: float = 0.0
    mutation_time: float = 0.0
    evaluation_time: float = 0.0
    repair_time: float = 0.0
    total_time: float = 0.0

    # Crossover statistics
    crossover_pairs_attempted: int = 0
    crossover_pairs_skipped: int = 0
    crossover_fallbacks: int = 0

    # Mutation statistics
    mutation_gene_trials: int = 0
    mutation_gene_changes: int = 0
    mutation_noop_chromosomes: int = 0
    mutation_gene_without_alternative: int = 0
    mutation_fallbacks: int = 0

    # Repair statistics
    repair_calls: int = 0
    repair_successes: int = 0
    repair_failures: int = 0
    repair_errors: int = 0
    repair_search_attempts: int = 0
    repair_changed_genes: int = 0

    initialization_repair_calls: int = 0
    initialization_repair_time: float = 0.0

    crossover_repair_calls: int = 0
    crossover_repair_time: float = 0.0

    mutation_repair_calls: int = 0
    mutation_repair_time: float = 0.0

    # Repair phase timings
    repair_validation_time: float = 0.0
    repair_candidate_preprocessing_time: float = 0.0
    repair_fixed_assignment_time: float = 0.0
    repair_class_ordering_time: float = 0.0
    repair_backtracking_time: float = 0.0
    repair_result_application_time: float = 0.0

    # Backtracking sub-phase timings
    # These are included in repair_backtracking_time.
    repair_candidate_permutation_time: float = 0.0
    repair_conflict_check_time: float = 0.0

    # Backtracking statistics
    repair_backtrack_nodes: int = 0
    repair_conflict_checks: int = 0
    repair_conflicts_detected: int = 0
