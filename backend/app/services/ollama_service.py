import logging

import httpx

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


async def generate_embedding(text: str) -> list[float] | None:
    """Ollama를 사용하여 텍스트의 임베딩 벡터를 생성한다."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/embeddings",
                json={
                    "model": settings.OLLAMA_EMBED_MODEL,
                    "prompt": text,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("embedding")
    except Exception as e:
        logger.error(f"임베딩 생성 실패: {e}")
        return None


async def generate_llm_response(prompt: str, max_tokens: int = 1024) -> str | None:
    """Ollama LLM을 사용하여 텍스트를 생성한다."""
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": settings.OLLAMA_LLM_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": 0.3,
                    },
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response")
    except Exception as e:
        logger.error(f"LLM 응답 생성 실패: {e}")
        return None


def build_rag_prompt(query: str, chunks: list[dict]) -> str:
    """RAG 검색 결과를 기반으로 LLM 프롬프트를 구성한다."""
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        source = chunk.get("doc_name", "문서")
        page = chunk.get("page_number")
        page_info = f" (p.{page})" if page else ""
        context_parts.append(f"[참고자료 {i}] {source}{page_info}\n{chunk['content']}")

    context = "\n\n".join(context_parts)

    return f"""당신은 SR 운영 관리 전문가입니다. 다음 운영 문서에서 검색된 내용을 참고하여 질문에 답변해주세요.

{context}

질문: {query}

위 참고자료를 바탕으로 답변해주세요. 답변 끝에 참고한 문서의 출처를 표시해주세요."""


def build_integrated_prompt(query: str, similar_srs: list[dict], chunks: list[dict]) -> str:
    """유사 SR + 문서 청크를 종합한 LLM 프롬프트를 구성한다."""
    parts = []

    if similar_srs:
        sr_texts = []
        for sr in similar_srs:
            res_summary = sr.get("resolutions_summary", "처리 내역 없음")
            sr_texts.append(f"- [{sr['title']}] 처리: {res_summary}")
        parts.append("[유사 SR 처리 내역]\n" + "\n".join(sr_texts))

    if chunks:
        chunk_texts = []
        for chunk in chunks:
            source = chunk.get("doc_name", "문서")
            page = chunk.get("page_number")
            page_info = f" (p.{page})" if page else ""
            chunk_texts.append(f"- {source}{page_info}: {chunk['content'][:200]}")
        parts.append("[관련 운영 문서]\n" + "\n".join(chunk_texts))

    context = "\n\n".join(parts)

    return f"""당신은 SR 운영 관리 전문가입니다. 다음 정보를 참고하여 SR 처리 방법을 추천해주세요.

{context}

[현재 SR]
{query}

위 정보를 종합하여 이 SR의 처리 방법을 추천해주세요. 참고한 출처를 답변 끝에 표시해주세요."""
