from itertools import combinations

import numpy as np

from ga.models import BoolMatrix, ClassId, ScheduledClass


def _sessions_overlap(
    class_a: ScheduledClass,
    class_b: ScheduledClass,
) -> bool:
    """Return True if two classes have at least one conflicting session."""

    for session_a in class_a.sessions:
        for session_b in class_b.sessions:

            # Different weekdays cannot conflict.
            if session_a.day != session_b.day:
                continue

            # Sessions must share at least one teaching week.
            if session_a.weeks.isdisjoint(session_b.weeks):
                continue

            # Check whether their time intervals overlap.
            if max(session_a.start_minute, session_b.start_minute) < min(
                session_a.end_minute, session_b.end_minute
            ):
                return True

    return False


def build_conflict_graph(
    classes: dict[ClassId, ScheduledClass],
    class_id_to_idx: dict[ClassId, int],
) -> tuple[list[list[int]], BoolMatrix]:
    """
    Build the class conflict graph.

    Args:
        classes:
            Mapping from external Class_Id to ScheduledClass.

        class_id_to_idx:
            Mapping from external Class_Id to internal class index.

    Returns:
        conflicts_by_class:
            conflicts_by_class[i] contains all class indices
            that conflict with class i.

        conflict_matrix:
            A symmetric boolean matrix where
            conflict_matrix[i, j] is True if classes i and j conflict.
    """

    number_of_classes = len(classes)

    # Validate that both mappings contain exactly the same class IDs.
    if classes.keys() != class_id_to_idx.keys():
        raise ValueError(
            "classes and class_id_to_idx must contain the same Class_Id values"
        )

    # Validate that internal indices are unique and contiguous.
    indices = list(class_id_to_idx.values())

    if sorted(indices) != list(range(number_of_classes)):
        raise ValueError("Class indices must be unique and contiguous from 0")

    # Build an array indexed by internal class index.
    class_list: list[ScheduledClass | None] = [None] * number_of_classes

    for class_id, scheduled_class in classes.items():

        if scheduled_class.info.class_id != class_id:
            raise ValueError(
                f"Class_Id mismatch: dictionary key {class_id}, "
                f"model ID {scheduled_class.info.class_id}"
            )

        class_idx = class_id_to_idx[class_id]
        class_list[class_idx] = scheduled_class

    # Convert to a list without optional elements.
    ordered_classes = [
        scheduled_class for scheduled_class in class_list if scheduled_class is not None
    ]

    # Use sets while constructing the graph to avoid duplicate edges.
    conflict_sets: list[set[int]] = [set() for _ in range(number_of_classes)]

    # Check every unordered pair of classes exactly once.
    for class_idx_a, class_idx_b in combinations(range(number_of_classes), 2):
        class_a = ordered_classes[class_idx_a]
        class_b = ordered_classes[class_idx_b]

        if _sessions_overlap(class_a, class_b):
            conflict_sets[class_idx_a].add(class_idx_b)
            conflict_sets[class_idx_b].add(class_idx_a)

    # Convert adjacency sets into sorted lists.
    conflicts_by_class = [sorted(neighbors) for neighbors in conflict_sets]

    # Build the symmetric adjacency matrix.
    conflict_matrix = np.zeros(
        (number_of_classes, number_of_classes),
        dtype=np.bool_,
    )

    for class_idx, neighbors in enumerate(conflicts_by_class):
        for neighbor_idx in neighbors:
            conflict_matrix[class_idx, neighbor_idx] = True

    return conflicts_by_class, conflict_matrix
