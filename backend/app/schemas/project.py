from datetime import datetime
from pydantic import BaseModel, field_validator

from app.schemas.common import UserBrief


class ProjectCreate(BaseModel):
    code: str | None = None
    name: str
    description: str | None = None

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        if len(v) < 1 or len(v) > 200:
            raise ValueError("프로젝트명은 1~200자여야 합니다")
        return v


class ProjectUpdate(BaseModel):
    code: str | None = None
    name: str
    description: str | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        if len(v) < 1 or len(v) > 200:
            raise ValueError("프로젝트명은 1~200자여야 합니다")
        return v


class SrCountSummary(BaseModel):
    total: int = 0
    접수: int = 0
    처리중: int = 0
    완료: int = 0
    보류: int = 0


class ProjectListItem(BaseModel):
    id: int
    code: str | None = None
    name: str
    description: str | None = None
    created_by: UserBrief
    is_active: bool
    sr_count: SrCountSummary
    doc_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


class ProjectDetail(BaseModel):
    id: int
    code: str | None = None
    name: str
    description: str | None = None
    created_by: UserBrief
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None
    sr_count: SrCountSummary
    recent_srs: list = []
    documents: list = []

    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    id: int
    code: str | None = None
    name: str
    description: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
