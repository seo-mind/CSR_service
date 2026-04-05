from pydantic import BaseModel, field_validator


class SimilarSrRequest(BaseModel):
    query: str
    project_id: int
    search_all_projects: bool = False
    min_similarity: float = 0.5
    limit: int = 10

    @field_validator("limit")
    @classmethod
    def limit_max(cls, v: int) -> int:
        return min(v, 20)


class RagSearchRequest(BaseModel):
    query: str
    project_id: int
    search_all_projects: bool = False
    limit: int = 5

    @field_validator("limit")
    @classmethod
    def limit_max(cls, v: int) -> int:
        return min(v, 10)


class IntegratedSearchRequest(BaseModel):
    query: str
    project_id: int
    step: int = 2

    @field_validator("step")
    @classmethod
    def step_range(cls, v: int) -> int:
        if v < 1 or v > 4:
            raise ValueError("step은 1~4 범위여야 합니다")
        return v


class RecommendRequest(BaseModel):
    title: str = ""
    description: str = ""
    project_id: int


class AiAnswerRequest(BaseModel):
    query: str
    similar_srs: list[dict] = []
    doc_chunks: list[dict] = []


class SimilarSrResult(BaseModel):
    sr_id: int
    title: str
    description_preview: str
    category: str
    status: str
    priority: str
    similarity: float
    project_name: str
    created_at: str
    resolutions: list[dict] = []


class RagChunkResult(BaseModel):
    doc_name: str
    file_type: str
    page_number: int | None = None
    content_preview: str
    similarity: float
    project_name: str = ""


class RagSearchResponse(BaseModel):
    query: str
    ai_answer: str
    source_chunks: list[RagChunkResult]
    total_found: int


class IntegratedSearchResponse(BaseModel):
    query: str
    current_step: int
    can_expand: bool
    similar_srs: list[SimilarSrResult] = []
    rag_results: RagSearchResponse | None = None
    ai_summary: str | None = None


class RecommendResponse(BaseModel):
    similar_srs: list[SimilarSrResult] = []
    related_docs: list[RagChunkResult] = []
    ai_recommendation: str | None = None
