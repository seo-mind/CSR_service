import logging

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.services.ollama_service import generate_embedding

settings = get_settings()
logger = logging.getLogger(__name__)


async def search_similar_srs(
    db: Session,
    query_text: str,
    project_id: int,
    search_all: bool = False,
    min_similarity: float = 0.5,
    limit: int = 10,
    exclude_sr_id: int | None = None,
) -> list[dict]:
    """pgvector를 사용하여 유사 SR을 검색한다."""
    query_embedding = await generate_embedding(query_text)
    if query_embedding is None:
        return []

    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    where_clauses = ["s.is_deleted = false", "s.embedding IS NOT NULL"]
    params = {
        "embedding": embedding_str,
        "min_sim": min_similarity,
        "limit": limit,
    }

    if not search_all:
        where_clauses.append("s.project_id = :project_id")
        params["project_id"] = project_id

    if exclude_sr_id:
        where_clauses.append("s.id != :exclude_sr_id")
        params["exclude_sr_id"] = exclude_sr_id

    where_sql = " AND ".join(where_clauses)

    sql = text(f"""
        SELECT
            s.id AS sr_id,
            s.title,
            LEFT(s.description, 100) AS description_preview,
            s.category,
            s.status,
            s.priority,
            s.created_at,
            p.name AS project_name,
            1 - (s.embedding <=> CAST(:embedding AS vector)) AS similarity
        FROM sr_tickets s
        JOIN projects p ON s.project_id = p.id
        WHERE {where_sql}
          AND 1 - (s.embedding <=> CAST(:embedding AS vector)) >= :min_sim
        ORDER BY s.embedding <=> CAST(:embedding AS vector)
        LIMIT :limit
    """)

    result = db.execute(sql, params)
    rows = result.fetchall()

    srs = []
    for row in rows:
        sr_dict = dict(row._mapping)
        sr_dict["created_at"] = sr_dict["created_at"].isoformat() if sr_dict["created_at"] else ""
        sr_dict["similarity"] = round(float(sr_dict["similarity"]), 3)

        # 처리 내역 조회
        res_sql = text("""
            SELECT r.content, r.resolution_type, r.created_at, u.name AS created_by_name
            FROM resolutions r
            JOIN users u ON r.created_by = u.id
            WHERE r.sr_id = :sr_id
            ORDER BY r.created_at
        """)
        res_rows = db.execute(res_sql, {"sr_id": sr_dict["sr_id"]}).fetchall()
        sr_dict["resolutions"] = [
            {
                "content": r.content,
                "resolution_type": r.resolution_type,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in res_rows
        ]

        # 처리 내역 요약
        if res_rows:
            sr_dict["resolutions_summary"] = res_rows[-1].content[:100]
        else:
            sr_dict["resolutions_summary"] = None

        srs.append(sr_dict)

    return srs


async def search_similar_chunks(
    db: Session,
    query_text: str,
    project_id: int,
    search_all: bool = False,
    min_similarity: float = 0.5,
    limit: int = 5,
) -> list[dict]:
    """pgvector를 사용하여 유사 문서 청크를 검색한다."""
    query_embedding = await generate_embedding(query_text)
    if query_embedding is None:
        return []

    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    where_clauses = ["d.process_status = '완료'", "dc.embedding IS NOT NULL"]
    params = {
        "embedding": embedding_str,
        "min_sim": min_similarity,
        "limit": limit,
    }

    if not search_all:
        where_clauses.append("d.project_id = :project_id")
        params["project_id"] = project_id

    where_sql = " AND ".join(where_clauses)

    sql = text(f"""
        SELECT
            dc.id,
            dc.content,
            dc.page_number,
            dc.chunk_index,
            d.doc_name,
            d.original_name,
            d.file_type,
            p.name AS project_name,
            1 - (dc.embedding <=> CAST(:embedding AS vector)) AS similarity
        FROM document_chunks dc
        JOIN documents d ON dc.document_id = d.id
        JOIN projects p ON d.project_id = p.id
        WHERE {where_sql}
          AND 1 - (dc.embedding <=> CAST(:embedding AS vector)) >= :min_sim
        ORDER BY dc.embedding <=> CAST(:embedding AS vector)
        LIMIT :limit
    """)

    result = db.execute(sql, params)
    rows = result.fetchall()

    chunks = []
    for row in rows:
        chunk = dict(row._mapping)
        chunk["similarity"] = round(float(chunk["similarity"]), 3)
        chunk["content_preview"] = chunk["content"][:200]
        chunks.append(chunk)

    return chunks
