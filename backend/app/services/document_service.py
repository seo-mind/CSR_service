import logging
import os
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.ollama_service import generate_embedding

settings = get_settings()
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"pdf", "docx", "hwp", "txt", "md"}


def get_file_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def save_upload_file(file_content: bytes, original_name: str, project_id: int) -> tuple[str, str]:
    """파일을 서버에 저장하고 (저장 파일명, 저장 경로)를 반환한다."""
    ext = get_file_extension(original_name)
    saved_name = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = Path(settings.UPLOAD_DIR) / str(project_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / saved_name
    file_path.write_bytes(file_content)
    return saved_name, str(file_path)


def extract_text_from_file(file_path: str, file_type: str) -> list[dict]:
    """파일에서 텍스트를 추출하여 페이지별 텍스트 목록을 반환한다."""
    pages = []

    if file_type == "pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append({"text": text, "page_number": i + 1})
        except Exception as e:
            logger.error(f"PDF 텍스트 추출 실패: {e}")

    elif file_type == "docx":
        try:
            from docx import Document as DocxDocument
            doc = DocxDocument(file_path)
            full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            if full_text.strip():
                pages.append({"text": full_text, "page_number": None})
        except Exception as e:
            logger.error(f"DOCX 텍스트 추출 실패: {e}")

    elif file_type in ("txt", "md"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
            if text.strip():
                pages.append({"text": text, "page_number": None})
        except UnicodeDecodeError:
            import chardet
            with open(file_path, "rb") as f:
                raw = f.read()
            detected = chardet.detect(raw)
            text = raw.decode(detected["encoding"] or "utf-8", errors="replace")
            if text.strip():
                pages.append({"text": text, "page_number": None})

    elif file_type == "hwp":
        # HWP 지원은 별도 라이브러리 필요, 기본적으로 텍스트 추출 시도
        logger.warning("HWP 파일은 현재 제한적으로 지원됩니다")

    return pages


def split_text_into_chunks(
    pages: list[dict],
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> list[dict]:
    """텍스트를 청크로 분할한다."""
    if chunk_size is None:
        chunk_size = settings.CHUNK_SIZE
    if chunk_overlap is None:
        chunk_overlap = settings.CHUNK_OVERLAP

    chunks = []
    chunk_index = 0

    for page_data in pages:
        text = page_data["text"]
        page_number = page_data.get("page_number")
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]

            if chunk_text.strip():
                chunks.append({
                    "content": chunk_text.strip(),
                    "page_number": page_number,
                    "char_start": start,
                    "char_end": min(end, len(text)),
                    "chunk_index": chunk_index,
                })
                chunk_index += 1

            start = end - chunk_overlap
            if start >= len(text):
                break

    return chunks


async def process_document(db: Session, document_id: int):
    """문서의 RAG 처리를 수행한다 (텍스트 추출 → 청크 분할 → 임베딩 생성)."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        return

    try:
        doc.process_status = "처리중"
        db.commit()

        # 1. 텍스트 추출
        pages = extract_text_from_file(doc.file_path, doc.file_type)
        if not pages:
            doc.process_status = "실패"
            doc.error_message = "텍스트를 추출할 수 없습니다"
            db.commit()
            return

        # 2. 청크 분할
        chunks = split_text_into_chunks(pages)
        if not chunks:
            doc.process_status = "실패"
            doc.error_message = "청크를 생성할 수 없습니다"
            db.commit()
            return

        # 3. 각 청크 임베딩 생성 및 저장
        saved_count = 0
        for chunk_data in chunks:
            embedding = await generate_embedding(chunk_data["content"])

            db_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk_data["chunk_index"],
                content=chunk_data["content"],
                page_number=chunk_data.get("page_number"),
                char_start=chunk_data.get("char_start"),
                char_end=chunk_data.get("char_end"),
                embedding=embedding,
            )
            db.add(db_chunk)
            saved_count += 1

        doc.process_status = "완료"
        doc.chunk_count = saved_count
        doc.error_message = None
        db.commit()

        logger.info(f"문서 처리 완료: {doc.doc_name}, 청크 {saved_count}개")

    except Exception as e:
        db.rollback()
        doc.process_status = "실패"
        doc.error_message = str(e)[:500]
        db.commit()
        logger.error(f"문서 처리 실패: {doc.doc_name}, {e}")
