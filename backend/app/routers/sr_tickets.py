import math
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.sr_ticket import SrTicket
from app.models.resolution import Resolution
from app.auth.jwt import get_current_user
from app.schemas.common import ApiResponse, PaginatedData, UserBrief
from app.schemas.sr_ticket import (
    SrCreate, SrUpdate, SrStatusUpdate, SrAssignUpdate,
    SrListItem, SrDetail, ResolutionBrief, SimilarSrBrief, RelatedDocBrief,
)
from app.services.ollama_service import generate_embedding
from app.services.search_service import search_similar_srs, search_similar_chunks

router = APIRouter(tags=["SR"])

# 상태 전이 규칙
VALID_TRANSITIONS = {
    "접수": ["처리중", "보류"],
    "처리중": ["완료", "보류"],
    "보류": ["처리중"],
    "완료": [],
}


@router.post("/api/projects/{project_id}/srs", status_code=201, response_model=ApiResponse)
async def create_sr(
    project_id: int,
    req: SrCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id, Project.is_active == True).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다")

    if req.assigned_to:
        assignee = db.query(User).filter(User.id == req.assigned_to, User.is_active == True).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="담당자를 찾을 수 없습니다")

    sr = SrTicket(
        project_id=project_id,
        title=req.title,
        description=req.description,
        category=req.category,
        priority=req.priority,
        status="접수",
        created_by=current_user.id,
        assigned_to=req.assigned_to,
    )
    db.add(sr)
    db.commit()
    db.refresh(sr)

    # 임베딩 생성 (비동기)
    embedding = await generate_embedding(f"{sr.title}. {sr.description}")
    if embedding:
        sr.embedding = embedding
        db.commit()

    return ApiResponse(
        data={
            "id": sr.id, "project_id": project_id, "title": sr.title,
            "status": sr.status, "created_at": sr.created_at.isoformat(),
        },
        message="SR이 등록되었습니다",
    )


@router.get("/api/projects/{project_id}/srs", response_model=ApiResponse[PaginatedData])
def list_srs(
    project_id: int,
    keyword: str = Query(default=""),
    status: str = Query(default=""),
    priority: str = Query(default=""),
    category: str = Query(default=""),
    assigned_to: int | None = Query(default=None),
    start_date: str = Query(default=""),
    end_date: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(SrTicket).filter(
        SrTicket.project_id == project_id,
        SrTicket.is_deleted == False,
    )

    if keyword:
        query = query.filter(
            (SrTicket.title.contains(keyword)) | (SrTicket.description.contains(keyword))
        )
    if status:
        statuses = [s.strip() for s in status.split(",")]
        query = query.filter(SrTicket.status.in_(statuses))
    if priority:
        priorities = [p.strip() for p in priority.split(",")]
        query = query.filter(SrTicket.priority.in_(priorities))
    if category:
        categories = [c.strip() for c in category.split(",")]
        query = query.filter(SrTicket.category.in_(categories))
    if assigned_to is not None:
        query = query.filter(SrTicket.assigned_to == assigned_to)
    if start_date:
        query = query.filter(SrTicket.created_at >= start_date)
    if end_date:
        query = query.filter(SrTicket.created_at <= end_date + "T23:59:59")

    total = query.count()

    # 정렬
    sort_column = getattr(SrTicket, sort_by, SrTicket.created_at)
    if sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    srs = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for sr in srs:
        creator = db.query(User).filter(User.id == sr.created_by).first()
        assignee = db.query(User).filter(User.id == sr.assigned_to).first() if sr.assigned_to else None
        res_count = db.query(func.count(Resolution.id)).filter(Resolution.sr_id == sr.id).scalar()

        items.append(SrListItem(
            id=sr.id,
            title=sr.title,
            category=sr.category,
            priority=sr.priority,
            status=sr.status,
            created_by=UserBrief(id=creator.id, name=creator.name) if creator else UserBrief(id=0, name=""),
            assigned_to=UserBrief(id=assignee.id, name=assignee.name) if assignee else None,
            resolution_count=res_count or 0,
            created_at=sr.created_at,
        ))

    return ApiResponse(data=PaginatedData(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total > 0 else 0,
    ))


@router.get("/api/srs/{sr_id}", response_model=ApiResponse[SrDetail])
async def get_sr(
    sr_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    creator = db.query(User).filter(User.id == sr.created_by).first()
    assignee = db.query(User).filter(User.id == sr.assigned_to).first() if sr.assigned_to else None
    project = db.query(Project).filter(Project.id == sr.project_id).first()

    # 처리 내역
    resolutions = db.query(Resolution).filter(Resolution.sr_id == sr_id).order_by(Resolution.created_at.asc()).all()
    res_list = []
    for r in resolutions:
        res_creator = db.query(User).filter(User.id == r.created_by).first()
        res_list.append(ResolutionBrief(
            id=r.id,
            content=r.content,
            resolution_type=r.resolution_type,
            created_by=UserBrief(id=res_creator.id, name=res_creator.name) if res_creator else UserBrief(id=0, name=""),
            created_at=r.created_at,
        ))

    # 유사 SR 검색
    similar_srs = []
    try:
        results = await search_similar_srs(
            db, f"{sr.title}. {sr.description}", sr.project_id,
            search_all=False, limit=5, exclude_sr_id=sr_id,
        )
        similar_srs = [
            SimilarSrBrief(
                sr_id=r["sr_id"], title=r["title"], status=r["status"],
                similarity=r["similarity"], project_name=r["project_name"],
                resolutions_summary=r.get("resolutions_summary"),
            )
            for r in results
        ]
    except Exception:
        pass

    # 관련 문서 검색
    related_docs = []
    try:
        chunks = await search_similar_chunks(
            db, f"{sr.title}. {sr.description}", sr.project_id,
            search_all=False, limit=3,
        )
        related_docs = [
            RelatedDocBrief(
                doc_name=c["doc_name"], page_number=c.get("page_number"),
                content_preview=c["content_preview"], similarity=c["similarity"],
            )
            for c in chunks
        ]
    except Exception:
        pass

    return ApiResponse(data=SrDetail(
        id=sr.id,
        project={"id": project.id, "name": project.name} if project else {},
        title=sr.title,
        description=sr.description,
        category=sr.category,
        priority=sr.priority,
        status=sr.status,
        created_by=UserBrief(id=creator.id, name=creator.name) if creator else UserBrief(id=0, name=""),
        assigned_to=UserBrief(id=assignee.id, name=assignee.name) if assignee else None,
        created_at=sr.created_at,
        updated_at=sr.updated_at,
        resolutions=res_list,
        similar_srs=similar_srs,
        related_docs=related_docs,
    ))


@router.put("/api/srs/{sr_id}", response_model=ApiResponse)
async def update_sr(
    sr_id: int,
    req: SrUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    title_changed = sr.title != req.title
    desc_changed = sr.description != req.description

    sr.title = req.title
    sr.description = req.description
    sr.category = req.category
    sr.priority = req.priority
    sr.assigned_to = req.assigned_to
    db.commit()

    # 제목/내용 변경 시 임베딩 재생성
    if title_changed or desc_changed:
        embedding = await generate_embedding(f"{sr.title}. {sr.description}")
        if embedding:
            sr.embedding = embedding
            db.commit()

    return ApiResponse(
        data={"id": sr.id, "title": sr.title, "updated_at": sr.updated_at.isoformat()},
        message="SR이 수정되었습니다",
    )


@router.patch("/api/srs/{sr_id}/status", response_model=ApiResponse)
def update_sr_status(
    sr_id: int,
    req: SrStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    allowed = VALID_TRANSITIONS.get(sr.status, [])
    if req.status not in allowed:
        raise HTTPException(status_code=400, detail=f"'{sr.status}' 상태에서 '{req.status}'로 변경할 수 없습니다")

    if req.status == "완료":
        res_count = db.query(func.count(Resolution.id)).filter(Resolution.sr_id == sr_id).scalar()
        if not res_count:
            raise HTTPException(status_code=400, detail="완료 처리를 위해서는 처리 내역이 최소 1건 이상 필요합니다")

    sr.status = req.status
    db.commit()

    return ApiResponse(
        data={"id": sr.id, "status": sr.status, "updated_at": sr.updated_at.isoformat()},
        message="SR 상태가 변경되었습니다",
    )


@router.patch("/api/srs/{sr_id}/assign", response_model=ApiResponse)
def assign_sr(
    sr_id: int,
    req: SrAssignUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    if req.assigned_to:
        user = db.query(User).filter(User.id == req.assigned_to, User.is_active == True).first()
        if not user:
            raise HTTPException(status_code=400, detail="담당자를 찾을 수 없습니다")

    sr.assigned_to = req.assigned_to
    db.commit()

    return ApiResponse(message="담당자가 지정되었습니다")


@router.delete("/api/srs/{sr_id}", response_model=ApiResponse)
def delete_sr(
    sr_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    sr.is_deleted = True
    db.commit()

    return ApiResponse(message="SR이 삭제되었습니다")
