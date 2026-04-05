from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.sr_ticket import SrTicket
from app.models.resolution import Resolution
from app.models.document import Document
from app.auth.jwt import get_current_user
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/api/dashboard", tags=["대시보드"])


@router.get("/summary", response_model=ApiResponse)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    projects = db.query(Project).filter(Project.is_active == True).order_by(Project.name).all()

    result = []
    for p in projects:
        rows = (
            db.query(SrTicket.status, func.count(SrTicket.id))
            .filter(SrTicket.project_id == p.id, SrTicket.is_deleted == False)
            .group_by(SrTicket.status)
            .all()
        )
        counts = {row[0]: row[1] for row in rows}
        doc_count = db.query(func.count(Document.id)).filter(Document.project_id == p.id).scalar()

        result.append({
            "project_id": p.id,
            "project_name": p.name,
            "sr_count": {
                "total": sum(counts.values()),
                "접수": counts.get("접수", 0),
                "처리중": counts.get("처리중", 0),
                "완료": counts.get("완료", 0),
                "보류": counts.get("보류", 0),
            },
            "doc_count": doc_count or 0,
        })

    return ApiResponse(data=result)


@router.get("/recent-srs", response_model=ApiResponse)
def get_recent_srs(
    project_id: int | None = Query(default=None, description="특정 프로젝트로 필터링"),
    limit: int = Query(default=10, ge=1, le=20),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    # 최근 등록 SR
    created_query = db.query(SrTicket).filter(SrTicket.is_deleted == False)
    if project_id:
        created_query = created_query.filter(SrTicket.project_id == project_id)
    recent_created = (
        created_query
        .order_by(SrTicket.created_at.desc())
        .limit(limit)
        .all()
    )

    created_items = []
    for sr in recent_created:
        project = db.query(Project).filter(Project.id == sr.project_id).first()
        created_items.append({
            "id": sr.id,
            "project_id": sr.project_id,
            "project_name": project.name if project else "",
            "title": sr.title,
            "status": sr.status,
            "priority": sr.priority,
            "created_at": sr.created_at.isoformat(),
        })

    # 최근 처리 완료 SR
    resolved_query = db.query(SrTicket).filter(SrTicket.is_deleted == False, SrTicket.status == "완료")
    if project_id:
        resolved_query = resolved_query.filter(SrTicket.project_id == project_id)
    recent_resolved = (
        resolved_query
        .order_by(SrTicket.updated_at.desc())
        .limit(limit)
        .all()
    )

    resolved_items = []
    for sr in recent_resolved:
        project = db.query(Project).filter(Project.id == sr.project_id).first()
        last_res = (
            db.query(Resolution)
            .filter(Resolution.sr_id == sr.id)
            .order_by(Resolution.created_at.desc())
            .first()
        )
        resolved_items.append({
            "id": sr.id,
            "project_id": sr.project_id,
            "project_name": project.name if project else "",
            "title": sr.title,
            "resolution_type": last_res.resolution_type if last_res else "",
            "resolved_at": sr.updated_at.isoformat(),
        })

    return ApiResponse(data={
        "recent_created": created_items,
        "recent_resolved": resolved_items,
    })
