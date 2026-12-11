import numpy as np

from ga.models import (
    ClassInfo,
    ScheduledClass,
    Session,
    Lecturer,
    GAProblem,
    Chromosome,
)


def test_scheduled_class():
    info = ClassInfo(
        class_id=171595,
        term=20261,
        course_id="IT1108",
        notes="Nhập môn lập trình",
        class_type="LT+BT",
        status="Đăng ký",
        registered_count=41,
        max_capacity=40,
        weekly_periods=3,
        semester_periods=54,
        class_size_coefficient=1.0,
        teaching_load=3.0,
    )

    session = Session(
        session_no=1,
        day=6,
        start_minute=750,
        end_minute=895,
        weeks=frozenset(range(3, 20)),
        session_periods=3,
    )

    scheduled_class = ScheduledClass(
        info=info,
        sessions=(session,),
    )

    assert scheduled_class.info.class_id == 171595
    assert len(scheduled_class.sessions) == 1
    assert 3 in scheduled_class.sessions[0].weeks


def test_lecturer():
    lecturer = Lecturer(
        lecturer_id="002.2012.0021",
        staff_id="4547005707714560",
        name="Ban Hà Bằng",
        email=None,
        position="Phó Giáo sư",
        degree="Phó Giáo sư",
        seniority="2008",
    )

    assert lecturer.lecturer_id == "002.2012.0021"
    assert lecturer.staff_id == "4547005707714560"


def test_chromosome():
    chromosome = Chromosome(genes=np.array([0, 1, 2, 0], dtype=np.int16))

    assert len(chromosome.genes) == 4
    assert chromosome.genes.dtype == np.int16
    assert chromosome.fitness is None


def test_ga_problem_counts():
    problem = GAProblem(
        class_id_to_idx={171595: 0},
        class_idx_to_id=(171595,),
        lecturer_id_to_idx={"002.2012.0021": 0},
        lecturer_idx_to_id=("002.2012.0021",),
        classes={},
        lecturers={},
        candidates_by_class=[[0]],
        candidate_masks=(1,),
        classes_by_lecturer=[[0]],
        role_matrix=np.array([[1]], dtype=np.int8),
        conflicts_by_class=[[]],
        conflict_matrix=np.array([[False]], dtype=np.bool_),
        conflict_masks=(0,),
        teaching_loads=np.array([3.0], dtype=np.float32),
        fixed_assignments={},
    )

    assert problem.number_of_classes == 1
    assert problem.number_of_lecturers == 1
