-- pgvector 확장 활성화
CREATE EXTENSION IF NOT EXISTS vector;

-- users
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    name            VARCHAR(100) NOT NULL,
    is_active       BOOLEAN      NOT NULL DEFAULT true,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_username UNIQUE (username)
);

-- projects
CREATE TABLE IF NOT EXISTS projects (
    id              SERIAL PRIMARY KEY,
    code            VARCHAR(50),
    name            VARCHAR(200) NOT NULL,
    description     TEXT,
    created_by      INTEGER      NOT NULL,
    is_active       BOOLEAN      NOT NULL DEFAULT true,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_projects_name UNIQUE (name),
    CONSTRAINT fk_projects_created_by FOREIGN KEY (created_by) REFERENCES users(id)
);
CREATE INDEX IF NOT EXISTS idx_projects_is_active ON projects(is_active);

-- sr_tickets
CREATE TABLE IF NOT EXISTS sr_tickets (
    id              SERIAL PRIMARY KEY,
    project_id      INTEGER      NOT NULL,
    title           VARCHAR(500) NOT NULL,
    description     TEXT         NOT NULL,
    category        VARCHAR(50)  NOT NULL,
    priority        VARCHAR(20)  NOT NULL DEFAULT '보통',
    status          VARCHAR(20)  NOT NULL DEFAULT '접수',
    created_by      INTEGER      NOT NULL,
    assigned_to     INTEGER,
    embedding       vector(768),
    is_deleted      BOOLEAN      NOT NULL DEFAULT false,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_sr_project     FOREIGN KEY (project_id) REFERENCES projects(id),
    CONSTRAINT fk_sr_created_by  FOREIGN KEY (created_by) REFERENCES users(id),
    CONSTRAINT fk_sr_assigned_to FOREIGN KEY (assigned_to) REFERENCES users(id),
    CONSTRAINT chk_sr_category   CHECK (category IN ('장애', '개선요청', '문의', '데이터처리', '권한요청')),
    CONSTRAINT chk_sr_priority   CHECK (priority IN ('긴급', '높음', '보통', '낮음')),
    CONSTRAINT chk_sr_status     CHECK (status IN ('접수', '처리중', '완료', '보류'))
);
CREATE INDEX IF NOT EXISTS idx_sr_project_id       ON sr_tickets(project_id);
CREATE INDEX IF NOT EXISTS idx_sr_status           ON sr_tickets(status);
CREATE INDEX IF NOT EXISTS idx_sr_composite_filter ON sr_tickets(project_id, status, is_deleted);
CREATE INDEX IF NOT EXISTS idx_sr_created_at       ON sr_tickets(created_at DESC);

-- resolutions
CREATE TABLE IF NOT EXISTS resolutions (
    id              SERIAL PRIMARY KEY,
    sr_id           INTEGER      NOT NULL,
    content         TEXT         NOT NULL,
    resolution_type VARCHAR(50)  NOT NULL,
    created_by      INTEGER      NOT NULL,
    embedding       vector(768),
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_res_sr         FOREIGN KEY (sr_id) REFERENCES sr_tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_res_created_by FOREIGN KEY (created_by) REFERENCES users(id),
    CONSTRAINT chk_res_type      CHECK (resolution_type IN ('해결', '우회처리', '에스컬레이션', '정보제공'))
);
CREATE INDEX IF NOT EXISTS idx_res_sr_id      ON resolutions(sr_id);
CREATE INDEX IF NOT EXISTS idx_res_created_at ON resolutions(sr_id, created_at);

-- documents
CREATE TABLE IF NOT EXISTS documents (
    id              SERIAL PRIMARY KEY,
    project_id      INTEGER       NOT NULL,
    doc_name        VARCHAR(300)  NOT NULL,
    doc_description TEXT,
    file_name       VARCHAR(500)  NOT NULL,
    original_name   VARCHAR(500)  NOT NULL,
    file_path       VARCHAR(1000) NOT NULL,
    file_size       BIGINT        NOT NULL,
    file_type       VARCHAR(20)   NOT NULL,
    process_status  VARCHAR(20)   NOT NULL DEFAULT '대기',
    error_message   TEXT,
    chunk_count     INTEGER       NOT NULL DEFAULT 0,
    uploaded_by     INTEGER       NOT NULL,
    created_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_doc_project     FOREIGN KEY (project_id) REFERENCES projects(id),
    CONSTRAINT fk_doc_uploaded_by FOREIGN KEY (uploaded_by) REFERENCES users(id),
    CONSTRAINT chk_doc_file_type      CHECK (file_type IN ('pdf', 'docx', 'hwp', 'txt', 'md')),
    CONSTRAINT chk_doc_process_status CHECK (process_status IN ('대기', '처리중', '완료', '실패'))
);
CREATE INDEX IF NOT EXISTS idx_doc_project_id     ON documents(project_id);
CREATE INDEX IF NOT EXISTS idx_doc_process_status ON documents(process_status);

-- document_chunks
CREATE TABLE IF NOT EXISTS document_chunks (
    id              SERIAL PRIMARY KEY,
    document_id     INTEGER   NOT NULL,
    chunk_index     INTEGER   NOT NULL,
    content         TEXT      NOT NULL,
    page_number     INTEGER,
    char_start      INTEGER,
    char_end        INTEGER,
    embedding       vector(768),
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_chunk_document FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_chunk_document_id ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_chunk_order       ON document_chunks(document_id, chunk_index);

-- 기본 관리자 계정 (비밀번호: admin123)
INSERT INTO users (username, password_hash, name)
VALUES ('admin', '$2b$12$DV8Q51pBhHEER9WDUode2OkjP/mc5QqZzcqKCdrebSe0o.kwG1Frm', '관리자')
ON CONFLICT (username) DO NOTHING;
