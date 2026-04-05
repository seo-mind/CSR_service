from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.sr_ticket import SrTicket
from app.models.resolution import Resolution
from app.auth.jwt import get_current_user
from app.schemas.common import ApiResponse, UserBrief
from app.schemas.resolution import ResolutionCreate, ResolutionUpdate, ResolutionResponse
from app.services.ollama_service import generate_embedding

router = APIRouter(tags=["처리내역"])


@router.post("/api/srs/{sr_id}/resolutions", status_code=201, response_model=ApiResponse[ResolutionResponse])
async def create_resolution(
    sr_id: int,
    req: ResolutionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    resolution = Resolution(
        sr_id=sr_id,
        content=req.content,
        resolution_type=req.resolution_type,
        created_by=current_user.id,
    )
    db.add(resolution)

    # SR 상태가 "접수"이면 "처리중"으로 자동 변경
    if sr.status == "접수":
        sr.status = "처리중"

    db.commit()
    db.refresh(resolution)

    # 임베딩 생성
    embedding = await generate_embedding(resolution.content)
    if embedding:
        resolution.embedding = embedding
        db.commit()

    return ApiResponse(
        data=ResolutionResponse(
            id=resolution.id,
            sr_id=sr_id,
            content=resolution.content,
            resolution_type=resolution.resolution_type,
            created_by=UserBrief(id=current_user.id, name=current_user.name),
            created_at=resolution.created_at,
            updated_at=resolution.updated_at,
        ),
        message="처리 내역이 등록되었습니다",
    )


@router.get("/api/srs/{sr_id}/resolutions", response_model=ApiResponse[list[ResolutionResponse]])
def list_resolutions(
    sr_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sr = db.query(SrTicket).filter(SrTicket.id == sr_id, SrTicket.is_deleted == False).first()
    if not sr:
        raise HTTPException(status_code=404, detail="SR을 찾을 수 없습니다")

    resolutions = (
        db.query(Resolution)
        .filter(Resolution.sr_id == sr_id)
        .order_by(Resolution.created_at.asc())
        .all()
    )

    items = []
    for r in resolutions:
        creator = db.query(User).filter(User.id == r.created_by).first()
        items.append(ResolutionResponse(
            id=r.id,
            sr_id=r.sr_id,
            content=r.content,
            resolution_type=r.resolution_type,
            created_by=UserBrief(id=creator.id, name=creator.name) if creator else UserBrief(id=0, name=""),
            created_at=r.created_at,
            updated_at=r.updated_at,
        ))

    return ApiResponse(data=items)


@router.put("/api/resolutions/{resolution_id}", response_model=ApiResponse[ResolutionResponse])
async def update_resolution(
    resolution_id: int,
    req: ResolutionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resolution = db.query(Resolution).filter(Resolution.id == resolution_id).first()
    if not resolution:
        raise HTTPException(status_code=404, detail="처리 내역을 찾을 수 없습니다")

    if resolution.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="본인이 작성한 처리 내역만 수정할 수 있습니다")

    content_changed = resolution.content != req.content
    resolution.content = req.content
    resolution.resolution_type = req.resolution_type
    db.commit()

    if content_changed:
        embedding = await generate_embedding(resolution.content)
        if embedding:
            resolution.embedding = embedding
            db.commit()

    db.refresh(resolution)

    return ApiResponse(
        data=ResolutionResponse(
            id=resolution.id,
            sr_id=resolution.sr_id,
            content=resolution.content,
            resolution_type=resolution.resolution_type,
            created_by=UserBrief(id=current_user.id, name=current_user.name),
            created_at=resolution.created_at,
            updated_at=resolution.updated_at,
        ),
        message="처리 내역이 수정되었습니다",
    )


@router.delete("/api/resolutions/{resolution_id}", response_model=ApiResponse)
def delete_resolution(
    resolution_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resolution = db.query(Resolution).filter(Resolution.id == resolution_id).first()
    if not resolution:
        raise HTTPException(status_code=404, detail="처리 내역을 찾을 수 없습니다")

    if resolution.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="본인이 작성한 처리 내역만 삭제할 수 있습니다")

    # 완료 SR의 마지막 처리 내역 삭제 방지
    sr = db.query(SrTicket).filter(SrTicket.id == resolution.sr_id).first()
    if sr and sr.status == "완료":
        res_count = db.query(func.count(Resolution.id)).filter(Resolution.sr_id == sr.id).scalar()
        if res_count <= 1:
            raise HTTPException(status_code=400, detail="완료된 SR의 마지막 처리 내역은 삭제할 수 없습니다")

    db.delete(resolution)
    db.commit()

    return ApiResponse(message="처리 내역이 삭제되었습니다")
