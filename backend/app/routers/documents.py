import asyncio
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.auth.jwt import get_current_user
from app.schemas.common import ApiResponse, UserBrief
from app.schemas.document import DocumentResponse, DocumentStatusResponse
from app.services.document_service import (
    ALLOWED_EXTENSIONS, get_file_extension, save_upload_file, process_document,
)
from app.config import get_settings

settings = get_settings()
router = APIRouter(tags=["문서"])


@router.post("/api/projects/{project_id}/docs", status_code=201, response_model=ApiResponse[DocumentResponse])
async def upload_document(
    project_id: int,
    file: UploadFile = File(...),
    doc_name: str = Form(default=""),
    doc_description: str = Form(default=""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id, Project.is_active == True).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다")

    ext = get_file_extension(file.filename or "")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"지원하지 않는 파일 형식입니다. ({', '.join(ALLOWED_EXTENSIONS)}만 가능)")

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="파일 크기가 50MB를 초과합니다")

    saved_name, saved_path = save_upload_file(content, file.filename or "file", project_id)

    doc = Document(
        project_id=project_id,
        doc_name=doc_name or file.filename or "문서",
        doc_description=doc_description or None,
        file_name=saved_name,
        original_name=file.filename or "file",
        file_path=saved_path,
        file_size=len(content),
        file_type=ext,
        process_status="대기",
        uploaded_by=current_user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 백그라운드에서 RAG 처리 시작
    asyncio.create_task(_process_document_background(doc.id))

    return ApiResponse(
        data=DocumentResponse(
            id=doc.id,
            project_id=project_id,
            doc_name=doc.doc_name,
            doc_description=doc.doc_description,
            original_name=doc.original_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            process_status=doc.process_status,
            chunk_count=doc.chunk_count,
            uploaded_by=UserBrief(id=current_user.id, name=current_user.name),
            created_at=doc.created_at,
        ),
        message="문서가 업로드되었습니다. RAG 처리가 진행 중입니다.",
    )


async def _process_document_background(document_id: int):
    """백그라운드에서 문서 RAG 처리를 수행한다."""
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        await process_document(db, document_id)
    finally:
        db.close()


@router.get("/api/projects/{project_id}/docs", response_model=ApiResponse[list[DocumentResponse]])
def list_documents(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    docs = (
        db.query(Document)
        .filter(Document.project_id == project_id)
        .order_by(Document.created_at.desc())
        .all()
    )

    items = []
    for doc in docs:
        uploader = db.query(User).filter(User.id == doc.uploaded_by).first()
        items.append(DocumentResponse(
            id=doc.id,
            project_id=doc.project_id,
            doc_name=doc.doc_name,
            doc_description=doc.doc_description,
            original_name=doc.original_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            process_status=doc.process_status,
            error_message=doc.error_message,
            chunk_count=doc.chunk_count,
            uploaded_by=UserBrief(id=uploader.id, name=uploader.name) if uploader else UserBrief(id=0, name=""),
            created_at=doc.created_at,
        ))

    return ApiResponse(data=items)


@router.get("/api/docs/{doc_id}/status", response_model=ApiResponse[DocumentStatusResponse])
def get_document_status(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="문서를 찾을 수 없습니다")

    return ApiResponse(data=DocumentStatusResponse(
        id=doc.id,
        doc_name=doc.doc_name,
        process_status=doc.process_status,
        chunk_count=doc.chunk_count,
        error_message=doc.error_message,
        updated_at=doc.updated_at,
    ))


@router.delete("/api/docs/{doc_id}", response_model=ApiResponse)
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="문서를 찾을 수 없습니다")

    # 청크 삭제 (cascade)
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).delete()

    # 파일 삭제
    import os
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    db.delete(doc)
    db.commit()

    return ApiResponse(message="문서가 삭제되었습니다")


@router.post("/api/docs/{doc_id}/reprocess", response_model=ApiResponse)
async def reprocess_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="문서를 찾을 수 없습니다")

    # 기존 청크 삭제
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).delete()
    doc.process_status = "대기"
    doc.chunk_count = 0
    doc.error_message = None
    db.commit()

    asyncio.create_task(_process_document_background(doc_id))

    return ApiResponse(message="문서 재처리가 시작되었습니다")
