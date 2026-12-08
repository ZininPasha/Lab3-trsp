import time

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from . import models, schemas, services
from .database import get_db
from .metrics import EXPORTS, VALIDATIONS

router = APIRouter()


def get_or_404(db: Session, model, object_id: int):
    obj = db.get(model, object_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} не найден")
    return obj


@router.post("/projects", response_model=schemas.ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    project = models.Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects", response_model=list[schemas.ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.scalars(select(models.Project).order_by(models.Project.id)).all()


@router.get("/projects/{project_id}", response_model=schemas.ProjectOut)
def read_project(project_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, models.Project, project_id)


@router.patch("/projects/{project_id}", response_model=schemas.ProjectOut)
def update_project(
    project_id: int, payload: schemas.ProjectUpdate, db: Session = Depends(get_db)
):
    project = get_or_404(db, models.Project, project_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = get_or_404(db, models.Project, project_id)
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/diagrams", response_model=schemas.DiagramOut, status_code=status.HTTP_201_CREATED)
def create_diagram(payload: schemas.DiagramCreate, db: Session = Depends(get_db)):
    get_or_404(db, models.Project, payload.project_id)
    current = db.scalar(
        select(func.max(models.Diagram.sequence_no)).where(
            models.Diagram.project_id == payload.project_id
        )
    )
    diagram = models.Diagram(
        project_id=payload.project_id,
        title=payload.title,
        template=payload.template,
        sequence_no=(current or 0) + 1,
    )
    db.add(diagram)
    db.commit()
    db.refresh(diagram)
    return diagram


@router.get("/diagrams", response_model=list[schemas.DiagramOut])
def list_diagrams(project_id: int | None = None, db: Session = Depends(get_db)):
    query = select(models.Diagram).order_by(models.Diagram.id)
    if project_id is not None:
        query = query.where(models.Diagram.project_id == project_id)
    return db.scalars(query).all()


@router.get("/diagrams/{diagram_id}", response_model=schemas.DiagramOut)
def read_diagram(diagram_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, models.Diagram, diagram_id)


@router.patch("/diagrams/{diagram_id}", response_model=schemas.DiagramOut)
def update_diagram(
    diagram_id: int, payload: schemas.DiagramUpdate, db: Session = Depends(get_db)
):
    diagram = get_or_404(db, models.Diagram, diagram_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(diagram, field, value)
    db.commit()
    db.refresh(diagram)
    return diagram


@router.delete("/diagrams/{diagram_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_diagram(diagram_id: int, db: Session = Depends(get_db)):
    diagram = get_or_404(db, models.Diagram, diagram_id)
    db.delete(diagram)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/diagrams/{diagram_id}/lifelines",
    response_model=schemas.LifelineOut,
    status_code=status.HTTP_201_CREATED,
)
def create_lifeline(
    diagram_id: int, payload: schemas.LifelineCreate, db: Session = Depends(get_db)
):
    get_or_404(db, models.Diagram, diagram_id)
    lifeline = models.Lifeline(diagram_id=diagram_id, **payload.model_dump())
    db.add(lifeline)
    db.commit()
    db.refresh(lifeline)
    return lifeline


@router.get("/diagrams/{diagram_id}/lifelines", response_model=list[schemas.LifelineOut])
def list_lifelines(diagram_id: int, db: Session = Depends(get_db)):
    get_or_404(db, models.Diagram, diagram_id)
    return db.scalars(
        select(models.Lifeline)
        .where(models.Lifeline.diagram_id == diagram_id)
        .order_by(models.Lifeline.position, models.Lifeline.id)
    ).all()


@router.post(
    "/diagrams/{diagram_id}/messages",
    response_model=schemas.MessageOut,
    status_code=status.HTTP_201_CREATED,
)
def create_message(
    diagram_id: int, payload: schemas.MessageCreate, db: Session = Depends(get_db)
):
    get_or_404(db, models.Diagram, diagram_id)
    source = db.get(models.Lifeline, payload.source_lifeline_id)
    target = db.get(models.Lifeline, payload.target_lifeline_id)
    if source is None or target is None:
        raise HTTPException(status_code=404, detail="Участник не найден")
    if source.diagram_id != diagram_id or target.diagram_id != diagram_id:
        raise HTTPException(status_code=404, detail="Участник относится к другой диаграмме")
    message = models.Message(diagram_id=diagram_id, **payload.model_dump())
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


@router.get("/diagrams/{diagram_id}/messages", response_model=list[schemas.MessageOut])
def list_messages(diagram_id: int, db: Session = Depends(get_db)):
    get_or_404(db, models.Diagram, diagram_id)
    return db.scalars(
        select(models.Message)
        .where(models.Message.diagram_id == diagram_id)
        .order_by(models.Message.seq)
    ).all()


@router.post("/diagrams/{diagram_id}/validate", response_model=schemas.ValidationRunOut)
def validate(diagram_id: int, db: Session = Depends(get_db)):
    diagram = get_or_404(db, models.Diagram, diagram_id)
    lifelines = db.scalars(
        select(models.Lifeline).where(models.Lifeline.diagram_id == diagram_id)
    ).all()
    messages = db.scalars(
        select(models.Message)
        .where(models.Message.diagram_id == diagram_id)
        .order_by(models.Message.seq)
    ).all()
    started = time.perf_counter()
    issues = services.validate_diagram(list(lifelines), list(messages))
    duration_ms = max(0, int((time.perf_counter() - started) * 1000))
    is_valid = not any(issue.severity == "error" for issue in issues)
    run = models.ValidationRun(
        diagram_id=diagram_id,
        is_valid=is_valid,
        issue_count=len(issues),
        duration_ms=duration_ms,
    )
    run.issues = [
        models.ValidationIssue(
            code=issue.code,
            severity=issue.severity,
            message=issue.message,
            hint=issue.hint,
        )
        for issue in issues
    ]
    diagram.is_valid = is_valid
    db.add(run)
    db.commit()
    db.refresh(run)
    VALIDATIONS.labels("valid" if is_valid else "invalid").inc()
    return run


@router.get(
    "/diagrams/{diagram_id}/validations", response_model=list[schemas.ValidationRunOut]
)
def list_validations(diagram_id: int, db: Session = Depends(get_db)):
    get_or_404(db, models.Diagram, diagram_id)
    return db.scalars(
        select(models.ValidationRun)
        .where(models.ValidationRun.diagram_id == diagram_id)
        .options(selectinload(models.ValidationRun.issues))
        .order_by(models.ValidationRun.id.desc())
    ).all()


@router.post("/diagrams/{diagram_id}/export", response_model=schemas.ExportOut)
def export_diagram(
    diagram_id: int, payload: schemas.ExportRequest, db: Session = Depends(get_db)
):
    diagram = get_or_404(db, models.Diagram, diagram_id)
    lifelines = db.scalars(
        select(models.Lifeline).where(models.Lifeline.diagram_id == diagram_id)
    ).all()
    messages = db.scalars(
        select(models.Message)
        .where(models.Message.diagram_id == diagram_id)
        .order_by(models.Message.seq)
    ).all()
    content = services.render_plantuml(diagram, list(lifelines), list(messages))
    filename = f"diagram-{diagram.id}.{payload.fmt}"
    export = models.ExportFile(
        diagram_id=diagram_id,
        fmt=payload.fmt,
        filename=filename,
        size_bytes=len(content.encode("utf-8")),
    )
    db.add(export)
    db.commit()
    EXPORTS.labels(payload.fmt).inc()
    return schemas.ExportOut(
        fmt=payload.fmt,
        filename=filename,
        size_bytes=export.size_bytes,
        content=content,
    )
