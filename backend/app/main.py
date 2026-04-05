from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import auth, projects, sr_tickets, resolutions, documents, search, dashboard

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(sr_tickets.router)
app.include_router(resolutions.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(dashboard.router)


# 전역 예외 핸들러
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "data": None,
            "message": "서버 오류가 발생했습니다",
        },
    )


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": settings.APP_NAME}
