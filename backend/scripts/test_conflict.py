from pathlib import Path

import numpy as np

from ga.loader import load_data
from ga.conflict import build_conflict_graph


def main() -> None:
    data_dir = Path("data/processed")

    classes, lecturers, eligibility = load_data(data_dir)

    class_idx_to_id = tuple(sorted(classes.keys()))

    class_id_to_idx = {class_id: idx for idx, class_id in enumerate(class_idx_to_id)}

    conflicts_by_class, conflict_matrix = build_conflict_graph(
        classes,
        class_id_to_idx,
    )

    number_of_classes = len(classes)

    # Count undirected conflict edges.
    number_of_edges = sum(len(neighbors) for neighbors in conflicts_by_class) // 2

    isolated_classes = [
        class_idx_to_id[idx]
        for idx, neighbors in enumerate(conflicts_by_class)
        if not neighbors
    ]

    print("Classes:", number_of_classes)
    print("Conflict edges:", number_of_edges)
    print("Isolated classes:", len(isolated_classes))

    print(
        "Matrix shape:",
        conflict_matrix.shape,
    )

    print(
        "Matrix dtype:",
        conflict_matrix.dtype,
    )

    print(
        "Matrix symmetric:",
        np.array_equal(
            conflict_matrix,
            conflict_matrix.T,
        ),
    )

    print(
        "Diagonal is False:",
        not np.any(np.diag(conflict_matrix)),
    )

    print("First 10 isolated classes:", isolated_classes[:10])


if __name__ == "__main__":
    main()
