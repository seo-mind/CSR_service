from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.sr_ticket import SrTicket
from app.models.document import Document
from app.auth.jwt import get_current_user
from app.schemas.common import ApiResponse, UserBrief
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectListItem, ProjectDetail,
    ProjectResponse, SrCountSummary,
)

router = APIRouter(prefix="/api/projects", tags=["프로젝트"])


def _get_sr_count(db: Session, project_id: int) -> SrCountSummary:
    rows = (
        db.query(SrTicket.status, func.count(SrTicket.id))
        .filter(SrTicket.project_id == project_id, SrTicket.is_deleted == False)
        .group_by(SrTicket.status)
        .all()
    )
    counts = {row[0]: row[1] for row in rows}
    return SrCountSummary(
        total=sum(counts.values()),
        접수=counts.get("접수", 0),
        처리중=counts.get("처리중", 0),
        완료=counts.get("완료", 0),
        보류=counts.get("보류", 0),
    )


@router.post("", status_code=201, response_model=ApiResponse[ProjectResponse])
def create_project(
    req: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(Project).filter(Project.name == req.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="이미 사용 중인 프로젝트명입니다")

    project = Project(code=req.code, name=req.name, description=req.description, created_by=current_user.id)
    db.add(project)
    db.commit()
    db.refresh(project)

    return ApiResponse(data=ProjectResponse.model_validate(project), message="프로젝트가 등록되었습니다")


@router.get("", response_model=ApiResponse[list[ProjectListItem]])
def list_projects(
    keyword: str = Query(default="", description="프로젝트명 검색"),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Project)
    if not include_inactive:
        query = query.filter(Project.is_active == True)
    if keyword:
        query = query.filter(Project.name.contains(keyword))

    projects = query.order_by(Project.created_at.desc()).all()
    items = []
    for p in projects:
        creator = db.query(User).filter(User.id == p.created_by).first()
        doc_count = db.query(func.count(Document.id)).filter(Document.project_id == p.id).scalar()
        items.append(ProjectListItem(
            id=p.id,
            code=p.code,
            name=p.name,
            description=p.description,
            created_by=UserBrief(id=creator.id, name=creator.name) if creator else UserBrief(id=0, name=""),
            is_active=p.is_active,
            sr_count=_get_sr_count(db, p.id),
            doc_count=doc_count or 0,
            created_at=p.created_at,
        ))

    return ApiResponse(data=items)


@router.get("/{project_id}", response_model=ApiResponse[ProjectDetail])
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다")

    creator = db.query(User).filter(User.id == project.created_by).first()

    # 최근 SR 5건
    recent_srs = (
        db.query(SrTicket)
        .filter(SrTicket.project_id == project_id, SrTicket.is_deleted == False)
        .order_by(SrTicket.created_at.desc())
        .limit(5)
        .all()
    )

    # 문서 목록
    docs = db.query(Document).filter(Document.project_id == project_id).order_by(Document.created_at.desc()).all()

    return ApiResponse(data=ProjectDetail(
        id=project.id,
        code=project.code,
        name=project.name,
        description=project.description,
        created_by=UserBrief(id=creator.id, name=creator.name) if creator else UserBrief(id=0, name=""),
        is_active=project.is_active,
        created_at=project.created_at,
        updated_at=project.updated_at or project.created_at,
        sr_count=_get_sr_count(db, project_id),
        recent_srs=[
            {"id": s.id, "title": s.title, "status": s.status, "priority": s.priority, "created_at": s.created_at.isoformat()}
            for s in recent_srs
        ],
        documents=[
            {"id": d.id, "doc_name": d.doc_name, "file_type": d.file_type, "process_status": d.process_status, "created_at": d.created_at.isoformat()}
            for d in docs
        ],
    ))


@router.put("/{project_id}", response_model=ApiResponse[ProjectResponse])
def update_project(
    project_id: int,
    req: ProjectUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다")

    existing = db.query(Project).filter(Project.name == req.name, Project.id != project_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="이미 사용 중인 프로젝트명입니다")

    if req.code is not None:
        project.code = req.code
    project.name = req.name
    project.description = req.description
    if req.is_active is not None:
        project.is_active = req.is_active
    db.commit()
    db.refresh(project)

    return ApiResponse(data=ProjectResponse.model_validate(project), message="프로젝트가 수정되었습니다")


@router.patch("/{project_id}/deactivate", response_model=ApiResponse)
def deactivate_project(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다")

    project.is_active = False
    db.commit()

    return ApiResponse(message="프로젝트가 비활성화되었습니다")
