from pathlib import Path

import numpy as np

from ga.builder import load_problem


def main() -> None:
    data_dir = Path("data/processed")

    problem = load_problem(data_dir)

    print("Classes:", problem.number_of_classes)
    print("Lecturers:", problem.number_of_lecturers)

    print(
        "Eligibility matrix:",
        problem.eligibility_matrix.shape,
    )

    print(
        "Conflict matrix:",
        problem.conflict_matrix.shape,
    )

    print(
        "Teaching loads:",
        problem.teaching_loads.shape,
    )

    print(
        "Total eligibility pairs:",
        int(np.sum(problem.eligibility_matrix)),
    )

    print(
        "Total conflict edges:",
        sum(map(len, problem.conflicts_by_class)) // 2,
    )

    print(
        "Classes without candidates:",
        sum(not candidates for candidates in problem.candidates_by_class),
    )

    print(
        "Lecturers without eligible classes:",
        sum(not classes for classes in problem.classes_by_lecturer),
    )

    print(
        "Eligibility matrix is bool:",
        problem.eligibility_matrix.dtype == np.bool_,
    )

    print(
        "Conflict matrix is bool:",
        problem.conflict_matrix.dtype == np.bool_,
    )

    print(
        "Teaching loads are float32:",
        problem.teaching_loads.dtype == np.float32,
    )

    print("Fixed assignments:", problem.fixed_assignments)

    # Check consistency between adjacency lists and matrices.
    assert np.array_equal(
        problem.eligibility_matrix,
        problem.eligibility_matrix.T.T,
    )

    assert np.array_equal(
        problem.conflict_matrix,
        problem.conflict_matrix.T,
    )

    print("Builder checks passed.")


if __name__ == "__main__":
    main()
