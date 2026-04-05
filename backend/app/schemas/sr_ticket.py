from datetime import datetime
from typing import Literal
from pydantic import BaseModel, field_validator

from app.schemas.common import UserBrief


CATEGORIES = ("장애", "개선요청", "문의", "데이터처리", "권한요청")
PRIORITIES = ("긴급", "높음", "보통", "낮음")
STATUSES = ("접수", "처리중", "완료", "보류")


class SrCreate(BaseModel):
    title: str
    description: str
    category: str
    priority: str = "보통"
    assigned_to: int | None = None

    @field_validator("title")
    @classmethod
    def title_valid(cls, v: str) -> str:
        if len(v) < 1 or len(v) > 500:
            raise ValueError("제목은 1~500자여야 합니다")
        return v

    @field_validator("description")
    @classmethod
    def description_valid(cls, v: str) -> str:
        if len(v) < 10:
            raise ValueError("상세 내용은 최소 10자 이상이어야 합니다")
        return v

    @field_validator("category")
    @classmethod
    def category_valid(cls, v: str) -> str:
        if v not in CATEGORIES:
            raise ValueError(f"카테고리는 {', '.join(CATEGORIES)} 중 하나여야 합니다")
        return v

    @field_validator("priority")
    @classmethod
    def priority_valid(cls, v: str) -> str:
        if v not in PRIORITIES:
            raise ValueError(f"우선순위는 {', '.join(PRIORITIES)} 중 하나여야 합니다")
        return v


class SrUpdate(SrCreate):
    pass


class SrStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def status_valid(cls, v: str) -> str:
        if v not in STATUSES:
            raise ValueError(f"상태는 {', '.join(STATUSES)} 중 하나여야 합니다")
        return v


class SrAssignUpdate(BaseModel):
    assigned_to: int | None = None


class SrListItem(BaseModel):
    id: int
    title: str
    category: str
    priority: str
    status: str
    created_by: UserBrief
    assigned_to: UserBrief | None = None
    resolution_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


class ResolutionBrief(BaseModel):
    id: int
    content: str
    resolution_type: str
    created_by: UserBrief
    created_at: datetime

    class Config:
        from_attributes = True


class SimilarSrBrief(BaseModel):
    sr_id: int
    title: str
    status: str
    similarity: float
    project_name: str
    resolutions_summary: str | None = None


class RelatedDocBrief(BaseModel):
    doc_name: str
    page_number: int | None = None
    content_preview: str
    similarity: float


class SrDetail(BaseModel):
    id: int
    project: dict
    title: str
    description: str
    category: str
    priority: str
    status: str
    created_by: UserBrief
    assigned_to: UserBrief | None = None
    created_at: datetime
    updated_at: datetime
    resolutions: list[ResolutionBrief] = []
    similar_srs: list[SimilarSrBrief] = []
    related_docs: list[RelatedDocBrief] = []

    class Config:
        from_attributes = True
