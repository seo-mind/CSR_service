# SR 운영 관리 시스템

AI 기반 유사 SR 검색 및 RAG 문서 검색을 제공하는 웹 기반 SR 관리 도구

## 기술 스택

- **Backend**: FastAPI (Python 3.12 권장)
- **Frontend**: Vue.js 3 + Element Plus + Vite
- **Database**: PostgreSQL 16 + pgvector
- **AI**: Ollama (nomic-embed-text + EEVE-Korean-2.8B/10.8B)
- **RAG**: LangChain + pgvector

## 실행 방법

### 1. 사전 준비

- Docker / Docker Compose 설치
- Python 3.12 설치 (3.14는 일부 패키지 미지원, 3.12 권장)
- Node.js 18+ 설치
- Ollama 설치 (https://ollama.com)

### 2. Ollama 모델 다운로드

```bash
# 임베딩 모델 (필수)
ollama pull nomic-embed-text

# LLM 모델 (택 1)
# 고성능 - RAM 16GB, VRAM 8GB 이상 권장
ollama pull bnksys/yanolja-eeve-korean-instruct-10.8b

# 경량 버전 - 저사양 PC용
ollama pull bnksys/eeve:2.8b-korean-text-q8-v1
```

### 3. PostgreSQL 실행 (Docker)

```bash
docker-compose up -d
```

PostgreSQL + pgvector가 5432 포트에서 실행됩니다.
초기 테이블과 관리자 계정(admin/admin123)이 자동 생성됩니다.

### 4. 백엔드 실행

```bash
cd backend

# Python 3.12 가상환경 생성 (최초 1회)
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate  # Mac/Linux

pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API 문서: http://localhost:8000/docs

### 5. 프론트엔드 실행

```bash
cd frontend
npm install
npm run dev
```

접속: http://localhost:5173

### 6. 로그인

- 관리자 계정: `admin` / `admin123`
- 또는 회원가입 후 사용

## 프로젝트 구조

```
SR관리시스템/
├── docs/                    # 설계 문서
│   ├── 01_서비스소개서.md
│   ├── 02_기능정의서.md
│   ├── 03_화면설계서.md
│   ├── 04_데이터모델설계서.md
│   └── 05_API설계서.md
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI 앱
│   │   ├── config.py         # 설정
│   │   ├── database.py       # DB 연결
│   │   ├── auth/jwt.py       # JWT 인증
│   │   ├── models/           # SQLAlchemy 모델
│   │   ├── schemas/          # Pydantic 스키마
│   │   ├── routers/          # API 라우터
│   │   └── services/         # 비즈니스 로직
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── api/              # API 호출
│   │   ├── stores/           # Pinia 상태관리
│   │   ├── router/           # Vue Router
│   │   └── views/            # 페이지 컴포넌트
│   ├── package.json
│   └── vite.config.js
├── db/init.sql               # DB 초기화 SQL
└── docker-compose.yml        # PostgreSQL 컨테이너
```

## 주요 기능

1. **프로젝트 관리** - 프로젝트별 SR/문서 분리 관리
2. **SR CRUD** - 등록/수정/조회/상태관리/담당자지정
3. **처리 내역** - SR별 타임라인 형태 처리 기록
4. **AI 유사 SR 검색** - Ollama 임베딩 + pgvector 코사인 유사도
5. **문서 RAG** - PDF/DOCX/TXT 업로드 → 청크 분할 → 벡터 검색 → LLM 답변 생성
6. **4단계 통합 검색** - 프로젝트 SR → 프로젝트 문서 → 전체 SR → 전체 문서
7. **SR 등록 시 실시간 추천** - 입력 중 유사 SR + 문서 자동 추천

## 환경 변수 (.env)

```
DATABASE_URL=postgresql://sradmin:srpassword@localhost:5432/sr_management
JWT_SECRET_KEY=your-secret-key
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBED_MODEL=nomic-embed-text
# 고성능: bnksys/yanolja-eeve-korean-instruct-10.8b
# 경량:   bnksys/eeve:2.8b-korean-text-q8-v1
OLLAMA_LLM_MODEL=bnksys/eeve:2.8b-korean-text-q8-v1
```
