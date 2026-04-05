from datetime import datetime
from pydantic import BaseModel, field_validator

from app.schemas.common import UserBrief

RESOLUTION_TYPES = ("해결", "우회처리", "에스컬레이션", "정보제공")


class ResolutionCreate(BaseModel):
    content: str
    resolution_type: str

    @field_validator("content")
    @classmethod
    def content_valid(cls, v: str) -> str:
        if len(v) < 10:
            raise ValueError("처리 내용은 최소 10자 이상이어야 합니다")
        return v

    @field_validator("resolution_type")
    @classmethod
    def type_valid(cls, v: str) -> str:
        if v not in RESOLUTION_TYPES:
            raise ValueError(f"처리 유형은 {', '.join(RESOLUTION_TYPES)} 중 하나여야 합니다")
        return v


class ResolutionUpdate(ResolutionCreate):
    pass


class ResolutionResponse(BaseModel):
    id: int
    sr_id: int
    content: str
    resolution_type: str
    created_by: UserBrief
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
