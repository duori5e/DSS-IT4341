from pathlib import Path

import numpy as np

from ga.models import (
    ClassId,
    FloatArray,
    LecturerCourseRole,
    RoleMatrix,
    GAProblem,
    Lecturer,
    ScheduledClass,
)
from ga.loader import load_data
from ga.conflict import build_conflict_graph


def build_problem(
    classes: dict[ClassId, ScheduledClass],
    lecturers: dict[str, Lecturer],
    lecturer_course_roles: dict[tuple[str, str], LecturerCourseRole],
    fixed_assignments: dict[ClassId, str] | None = None,
) -> GAProblem:
    """Build a complete GAProblem from loaded datasets."""

    # --------------------------------------------------------
    # 1. Build external ID <-> internal index mappings
    # --------------------------------------------------------

    class_idx_to_id = tuple(sorted(classes, key=lambda class_id: (isinstance(class_id, str), class_id)))

    class_id_to_idx = {class_id: idx for idx, class_id in enumerate(class_idx_to_id)}

    lecturer_idx_to_id = tuple(sorted(lecturers.keys()))

    lecturer_id_to_idx = {
        lecturer_id: idx for idx, lecturer_id in enumerate(lecturer_idx_to_id)
    }

    number_of_classes = len(class_idx_to_id)
    number_of_lecturers = len(lecturer_idx_to_id)

    # --------------------------------------------------------
    # 2. Build role matrix and derived eligibility structures
    # --------------------------------------------------------

    role_matrix: RoleMatrix = np.zeros(
        (number_of_classes, number_of_lecturers),
        dtype=np.int8,
    )

    # Index lecturer roles by course for efficient class lookup.
    roles_by_course: dict[str, dict[str, LecturerCourseRole]] = {}

    for (course_id, lecturer_id), role in lecturer_course_roles.items():
        if lecturer_id not in lecturer_id_to_idx:
            raise ValueError(
                f"Lecturer-course data references unknown Lecturer_ID: {lecturer_id}"
            )

        roles_by_course.setdefault(course_id, {})[lecturer_id] = role

    candidates_by_class: list[list[int]] = [[] for _ in range(number_of_classes)]
    classes_by_lecturer: list[list[int]] = [[] for _ in range(number_of_lecturers)]

    classes_without_candidates: list[tuple[ClassId, str]] = []

    for class_idx, class_id in enumerate(class_idx_to_id):
        course_id = classes[class_id].info.course_id
        course_roles = roles_by_course.get(course_id, {})

        candidate_indices = sorted(
            lecturer_id_to_idx[lecturer_id] for lecturer_id in course_roles
        )

        if not candidate_indices:
            classes_without_candidates.append((class_id, course_id))
            continue

        candidates_by_class[class_idx] = candidate_indices

        for lecturer_idx in candidate_indices:
            lecturer_id = lecturer_idx_to_id[lecturer_idx]
            role_matrix[class_idx, lecturer_idx] = int(course_roles[lecturer_id])
            classes_by_lecturer[lecturer_idx].append(class_idx)

    candidate_masks = []

    for lecturer_candidates in candidates_by_class:
        mask = 0

        for lecturer_idx in lecturer_candidates:
            mask |= 1 << lecturer_idx

        candidate_masks.append(mask)

    # Every class must have at least one eligible lecturer.
    if classes_without_candidates:
        details = "\n".join(
            f"  Class_Id={class_id}, Course_Id={course_id}"
            for class_id, course_id in classes_without_candidates
        )

        raise ValueError("Some classes have no eligible lecturers:\n" f"{details}")

    # --------------------------------------------------------
    # 3. Build conflict graph
    # --------------------------------------------------------

    conflicts_by_class, conflict_matrix = build_conflict_graph(
        classes=classes,
        class_id_to_idx=class_id_to_idx,
    )

    # Build conflict bitmasks for fast conflict checking.
    conflict_masks: list[int] = []

    for neighbors in conflicts_by_class:
        mask = 0

        for neighbor_idx in neighbors:
            mask |= 1 << neighbor_idx

        conflict_masks.append(mask)

    # --------------------------------------------------------
    # 4. Build teaching load array
    # --------------------------------------------------------

    teaching_loads: FloatArray = np.array(
        [classes[class_id].info.teaching_load for class_id in class_idx_to_id],
        dtype=np.float32,
    )

    # --------------------------------------------------------
    # 5. Resolve fixed assignments (external IDs -> internal indices)
    # --------------------------------------------------------

    fixed_assignments = fixed_assignments or {}

    resolved_fixed_assignments: dict[int, int] = {}

    for class_id, lecturer_id in fixed_assignments.items():

        # Validate class ID
        if class_id not in class_id_to_idx:
            raise ValueError(
                f"Fixed assignment references unknown Class_Id: {class_id}"
            )

        # Validate lecturer ID
        if lecturer_id not in lecturer_id_to_idx:
            raise ValueError(
                f"Fixed assignment references unknown Lecturer_ID: {lecturer_id}"
            )

        class_idx = class_id_to_idx[class_id]
        lecturer_idx = lecturer_id_to_idx[lecturer_id]

        # Validate lecturer eligibility for the class
        if lecturer_idx not in candidates_by_class[class_idx]:
            raise ValueError(
                f"Lecturer {lecturer_id} is not eligible for " f"Class_Id={class_id}"
            )

        resolved_fixed_assignments[class_idx] = lecturer_idx

    # Validate fixed assignments against timetable conflicts
    fixed_classes_by_lecturer: dict[int, list[int]] = {}

    for class_idx, lecturer_idx in resolved_fixed_assignments.items():
        fixed_classes_by_lecturer.setdefault(lecturer_idx, []).append(class_idx)

    for lecturer_idx, class_indices in fixed_classes_by_lecturer.items():
        assigned_classes = sorted(class_indices)

        for i, class_idx in enumerate(assigned_classes):
            for other_class_idx in assigned_classes[i + 1 :]:

                if other_class_idx in conflicts_by_class[class_idx]:
                    lecturer_id = lecturer_idx_to_id[lecturer_idx]
                    class_id = class_idx_to_id[class_idx]
                    other_class_id = class_idx_to_id[other_class_idx]

                    raise ValueError(
                        "Fixed assignments contain timetable conflict: "
                        f"Lecturer_ID={lecturer_id}, "
                        f"Class_Id={class_id}, "
                        f"Class_Id={other_class_id}"
                    )

    # --------------------------------------------------------
    # 6. Assemble GAProblem
    # --------------------------------------------------------

    return GAProblem(
        class_id_to_idx=class_id_to_idx,
        class_idx_to_id=class_idx_to_id,
        lecturer_id_to_idx=lecturer_id_to_idx,
        lecturer_idx_to_id=lecturer_idx_to_id,
        classes=classes,
        lecturers=lecturers,
        candidates_by_class=candidates_by_class,
        candidate_masks=tuple(candidate_masks),
        classes_by_lecturer=classes_by_lecturer,
        role_matrix=role_matrix,
        conflicts_by_class=conflicts_by_class,
        conflict_matrix=conflict_matrix,
        conflict_masks=tuple(conflict_masks),
        teaching_loads=teaching_loads,
        fixed_assignments=resolved_fixed_assignments,
    )


def load_problem(
    data_dir: Path,
    fixed_assignments: dict[int, str] | None = None,
) -> GAProblem:
    """Load processed datasets and build a complete GAProblem."""

    classes, lecturers, lecturer_course_roles = load_data(data_dir)

    return build_problem(
        classes=classes,
        lecturers=lecturers,
        lecturer_course_roles=lecturer_course_roles,
        fixed_assignments=fixed_assignments,
    )
