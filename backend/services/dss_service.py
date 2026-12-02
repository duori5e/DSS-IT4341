import logging
from threading import Lock
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from crud.dss import read_scenario
from ga.algorithm import GAConfig, run_ga
from ga.builder import build_problem
from ga.evaluation import evaluate_chromosome
from ga.models import ClassInfo, GAProblem, Lecturer, LecturerCourseRole, ScheduledClass
from ga.models import Session as TeachingSession
from preprocessing.classes.workload import get_class_size_coefficient
from schemas.dss import DSSAssignment, DSSRunRequest, DSSRunResponse, DSSRunResult


logger = logging.getLogger(__name__)
MAX_RECENT_RUNS = 32
run_lock = Lock()
runs: dict[UUID, DSSRunResponse] = {}


class RunInProgress(Exception):
    def __init__(self, run_id: UUID):
        self.run_id = run_id


def build_scenario_problem(db: Session, request: DSSRunRequest) -> GAProblem:
    records, eligibility = read_scenario(db, request.term)
    if not records:
        raise ValueError(f"Không tìm thấy lớp học phần kỳ {request.term}")

    classes = {}
    for record in records:
        if not record.course_id or not record.sessions or not record.max_capacity:
            raise ValueError(f"Lớp {record.class_id} cần có học phần, lịch học và sĩ số tối đa")
        sessions = tuple(
            TeachingSession(
                session_no=session.session_no, day=session.day,
                start_minute=session.start_minute, end_minute=session.end_minute,
                weeks=frozenset(session.weeks), session_periods=session.session_periods,
            )
            for session in record.sessions
        )
        weekly_periods = sum(session.session_periods for session in sessions)
        semester_periods = sum(session.session_periods * len(session.weeks) for session in sessions)
        coefficient = get_class_size_coefficient(record.max_capacity)
        classes[record.class_id] = ScheduledClass(
            info=ClassInfo(
                class_id=record.class_id, term=record.term, course_id=record.course_id,
                notes=record.notes, class_type=record.class_type or "", status=record.status or "",
                registered_count=record.registered_count or 0, max_capacity=record.max_capacity,
                weekly_periods=weekly_periods, semester_periods=semester_periods,
                class_size_coefficient=coefficient, teaching_load=semester_periods * coefficient,
            ),
            sessions=sessions,
        )

    roles = {}
    lecturers = {}
    for relation, lecturer in eligibility:
        # A legacy relation without a role still represents an eligible lecturer.
        role = LecturerCourseRole.__members__.get(
            (relation.role or "").strip().upper(), LecturerCourseRole.MEMBER,
        )
        if role == LecturerCourseRole.INELIGIBLE:
            continue
        roles[relation.course_id, relation.lecturer_id] = role
        if lecturer.lecturer_id not in lecturers:
            lecturers[lecturer.lecturer_id] = Lecturer(
                lecturer_id=lecturer.lecturer_id, staff_id=lecturer.staff_id or "",
                name=lecturer.lecture_name or lecturer.lecturer_id, email=lecturer.email,
                position=lecturer.position, degree=lecturer.degree, seniority=None,
            )
    return build_problem(classes, lecturers, roles, request.fixed_assignments)


def queue_run(term: str) -> DSSRunResponse:
    with run_lock:
        for run in runs.values():
            if run.status in {"queued", "running"}:
                raise RunInProgress(run.run_id)
        if len(runs) >= MAX_RECENT_RUNS:
            del runs[next(iter(runs))]
        run = DSSRunResponse(run_id=uuid4(), term=term, status="queued")
        runs[run.run_id] = run
        return run


def get_run(run_id: UUID) -> DSSRunResponse | None:
    with run_lock:
        return runs.get(run_id)


def execute_run(run_id: UUID, problem: GAProblem, config: GAConfig) -> None:
    with run_lock:
        run = runs[run_id]
        runs[run_id] = run.model_copy(update={"status": "running"})
    try:
        result = run_ga(problem, config)
        metrics = evaluate_chromosome(problem, result.best_chromosome)
        assignments = []
        for class_index, lecturer_index_raw in enumerate(result.best_chromosome.genes):
            lecturer_index = int(lecturer_index_raw)
            class_id = problem.class_idx_to_id[class_index]
            lecturer_id = problem.lecturer_idx_to_id[lecturer_index]
            info = problem.classes[class_id].info
            assignments.append(DSSAssignment(
                class_id=str(class_id), course_id=info.course_id, lecturer_id=lecturer_id,
                lecturer_name=problem.lecturers[lecturer_id].name, teaching_load=info.teaching_load,
                role=LecturerCourseRole(problem.role_matrix[class_index, lecturer_index]).name,
                is_fixed=class_index in problem.fixed_assignments,
            ))
        finished = run.model_copy(update={
            "status": "completed",
            "result": DSSRunResult(
                best_fitness=result.best_fitness, generations_run=result.generations_run,
                stop_reason=result.stop_reason, role_suitability=metrics.role_suitability,
                load_balance=metrics.load_balance, assignments=assignments,
            ),
        })
    except Exception:
        logger.exception("DSS run %s failed", run_id)
        finished = run.model_copy(update={
            "status": "failed", "error": "Không tìm được phương án phân công cho lượt chạy này",
        })
    with run_lock:
        runs[run_id] = finished
