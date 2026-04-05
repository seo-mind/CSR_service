from datetime import datetime
from pydantic import BaseModel

from app.schemas.common import UserBrief


class DocumentResponse(BaseModel):
    id: int
    project_id: int
    doc_name: str
    doc_description: str | None = None
    original_name: str
    file_type: str
    file_size: int
    process_status: str
    error_message: str | None = None
    chunk_count: int
    uploaded_by: UserBrief
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentStatusResponse(BaseModel):
    id: int
    doc_name: str
    process_status: str
    chunk_count: int
    error_message: str | None = None
    updated_at: datetime

    class Config:
        from_attributes = True
