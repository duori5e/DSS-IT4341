from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from database.connection import get_db
from crud import dss as crud_dss
from ga.algorithm import GAConfig
from schemas import dss as schema_dss
from services import dss_service

router = APIRouter(
    prefix="/api/dss",
    tags=["DSS Algorithm"]
)

@router.get("/scenario-inputs", response_model=schema_dss.ScenarioInputResponse)
def get_scenario_inputs(term: str | None = None, db: Session = Depends(get_db)):
    data = crud_dss.get_dss_inputs(db, term)
    return {
        "scenario_name": "Kịch bản khởi tạo (Mặc định)",
        "total_classes": len(data),
        "data": data
    }


@router.post("/runs", response_model=schema_dss.DSSRunResponse, status_code=status.HTTP_202_ACCEPTED)
def start_run(
    request: schema_dss.DSSRunRequest,
    response: Response,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    config = GAConfig(
        population_size=request.population_size,
        max_generations=request.max_generations,
        random_seed=request.random_seed,
    )
    try:
        problem = dss_service.build_scenario_problem(db, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    # Release the snapshot before the GA begins its CPU-bound work.
    db.close()
    try:
        run = dss_service.queue_run(request.term)
    except dss_service.RunInProgress as exc:
        raise HTTPException(status_code=409, detail={"run_id": str(exc.run_id)}) from exc

    background_tasks.add_task(dss_service.execute_run, run.run_id, problem, config)
    response.headers["Location"] = f"/api/dss/runs/{run.run_id}"
    return run


@router.get("/runs/{run_id}", response_model=schema_dss.DSSRunResponse)
def read_run(run_id: UUID):
    run = dss_service.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt chạy DSS")
    return run
