from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.auth.jwt import get_current_user
from app.schemas.common import ApiResponse
from app.schemas.search import (
    SimilarSrRequest, RagSearchRequest, IntegratedSearchRequest,
    RecommendRequest, AiAnswerRequest,
    SimilarSrResult, RagChunkResult, RagSearchResponse,
    IntegratedSearchResponse, RecommendResponse,
)
from app.services.search_service import search_similar_srs, search_similar_chunks
from app.services.ollama_service import (
    generate_llm_response, build_rag_prompt, build_integrated_prompt,
)

router = APIRouter(prefix="/api/search", tags=["AI 검색"])


@router.post("/similar-srs", response_model=ApiResponse)
async def search_similar(
    req: SimilarSrRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    results = await search_similar_srs(
        db, req.query, req.project_id,
        search_all=req.search_all_projects,
        min_similarity=req.min_similarity,
        limit=req.limit,
    )

    return ApiResponse(data={
        "query": req.query,
        "results": results,
        "total_found": len(results),
    })


@router.post("/rag", response_model=ApiResponse[RagSearchResponse])
async def search_rag(
    req: RagSearchRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    chunks = await search_similar_chunks(
        db, req.query, req.project_id,
        search_all=req.search_all_projects,
        limit=req.limit,
    )

    # LLM 답변 생성
    ai_answer = ""
    if chunks:
        prompt = build_rag_prompt(req.query, chunks)
        ai_answer = await generate_llm_response(prompt) or "AI 답변을 생성할 수 없습니다."

    source_chunks = [
        RagChunkResult(
            doc_name=c["doc_name"],
            file_type=c["file_type"],
            page_number=c.get("page_number"),
            content_preview=c["content_preview"],
            similarity=c["similarity"],
            project_name=c.get("project_name", ""),
        )
        for c in chunks
    ]

    return ApiResponse(data=RagSearchResponse(
        query=req.query,
        ai_answer=ai_answer,
        source_chunks=source_chunks,
        total_found=len(chunks),
    ))


@router.post("/integrated", response_model=ApiResponse[IntegratedSearchResponse])
async def search_integrated(
    req: IntegratedSearchRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    similar_srs = []
    rag_results = None
    ai_summary = None

    # 1단계: 같은 프로젝트 SR 검색
    srs_same = await search_similar_srs(
        db, req.query, req.project_id, search_all=False, limit=10,
    )
    similar_srs.extend(srs_same)

    # 2단계: 같은 프로젝트 문서 RAG
    if req.step >= 2:
        chunks_same = await search_similar_chunks(
            db, req.query, req.project_id, search_all=False, limit=5,
        )
        if chunks_same:
            prompt = build_rag_prompt(req.query, chunks_same)
            ai_answer = await generate_llm_response(prompt) or ""
            rag_results = RagSearchResponse(
                query=req.query,
                ai_answer=ai_answer,
                source_chunks=[
                    RagChunkResult(
                        doc_name=c["doc_name"], file_type=c["file_type"],
                        page_number=c.get("page_number"),
                        content_preview=c["content_preview"],
                        similarity=c["similarity"],
                    )
                    for c in chunks_same
                ],
                total_found=len(chunks_same),
            )

    # 3단계: 전체 프로젝트 SR
    if req.step >= 3:
        srs_all = await search_similar_srs(
            db, req.query, req.project_id, search_all=True, limit=10,
        )
        existing_ids = {s["sr_id"] for s in similar_srs}
        for sr in srs_all:
            if sr["sr_id"] not in existing_ids:
                similar_srs.append(sr)

    # 4단계: 전체 문서 RAG + AI 종합
    if req.step >= 4:
        chunks_all = await search_similar_chunks(
            db, req.query, req.project_id, search_all=True, limit=5,
        )
        sr_context = [
            {"title": s["title"], "resolutions_summary": s.get("resolutions_summary", "")}
            for s in similar_srs[:5]
        ]
        prompt = build_integrated_prompt(req.query, sr_context, chunks_all)
        ai_summary = await generate_llm_response(prompt)

    can_expand = req.step < 4

    sr_results = [
        SimilarSrResult(
            sr_id=s["sr_id"], title=s["title"],
            description_preview=s.get("description_preview", ""),
            category=s.get("category", ""), status=s.get("status", ""),
            priority=s.get("priority", ""), similarity=s["similarity"],
            project_name=s.get("project_name", ""),
            created_at=s.get("created_at", ""),
            resolutions=s.get("resolutions", []),
        )
        for s in similar_srs
    ]

    return ApiResponse(data=IntegratedSearchResponse(
        query=req.query,
        current_step=req.step,
        can_expand=can_expand,
        similar_srs=sr_results,
        rag_results=rag_results,
        ai_summary=ai_summary,
    ))


@router.post("/recommend", response_model=ApiResponse[RecommendResponse])
async def recommend(
    req: RecommendRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    combined_text = f"{req.title}. {req.description}".strip()
    if len(combined_text.replace(".", "").strip()) < 10:
        raise HTTPException(status_code=400, detail="검색을 위해 제목과 내용을 합계 10자 이상 입력해주세요")

    # 유사 SR
    srs = await search_similar_srs(
        db, combined_text, req.project_id, search_all=False, limit=5,
    )
    similar_srs = [
        SimilarSrResult(
            sr_id=s["sr_id"], title=s["title"],
            description_preview=s.get("description_preview", ""),
            category=s.get("category", ""), status=s.get("status", ""),
            priority=s.get("priority", ""), similarity=s["similarity"],
            project_name=s.get("project_name", ""),
            created_at=s.get("created_at", ""),
            resolutions=s.get("resolutions", []),
        )
        for s in srs
    ]

    # 문서 RAG
    chunks = await search_similar_chunks(
        db, combined_text, req.project_id, search_all=False, limit=3,
    )
    related_docs = [
        RagChunkResult(
            doc_name=c["doc_name"], file_type=c["file_type"],
            page_number=c.get("page_number"),
            content_preview=c["content_preview"],
            similarity=c["similarity"],
        )
        for c in chunks
    ]

    # AI 추천
    ai_recommendation = None
    if srs or chunks:
        sr_context = [
            {"title": s["title"], "resolutions_summary": s.get("resolutions_summary", "")}
            for s in srs[:3]
        ]
        prompt = build_integrated_prompt(combined_text, sr_context, chunks)
        ai_recommendation = await generate_llm_response(prompt)

    return ApiResponse(data=RecommendResponse(
        similar_srs=similar_srs,
        related_docs=related_docs,
        ai_recommendation=ai_recommendation,
    ))


@router.post("/ai-answer", response_model=ApiResponse)
async def generate_ai_answer(
    req: AiAnswerRequest,
    _: User = Depends(get_current_user),
):
    prompt = build_integrated_prompt(req.query, req.similar_srs, req.doc_chunks)
    answer = await generate_llm_response(prompt)

    if not answer:
        raise HTTPException(status_code=500, detail="AI 답변 생성에 실패했습니다. 잠시 후 다시 시도해주세요.")

    sources = []
    for sr in req.similar_srs:
        sources.append({"type": "sr", "title": sr.get("title", "")})
    for chunk in req.doc_chunks:
        sources.append({"type": "doc", "name": chunk.get("doc_name", ""), "page": chunk.get("page_number")})

    return ApiResponse(data={"answer": answer, "sources": sources})
