-- Schema cho dự án phân loại tài liệu multi-label (PostgreSQL)
-- Dùng Alembic để quản lý migration; file này là bản tham chiếu.

-- CREATE EXTENSION IF NOT EXISTS vector;  -- chỉ cần khi làm RAG (pgvector)

CREATE TABLE users (
    id            BIGSERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'user'
                  CHECK (role IN ('user', 'admin')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE labels (
    id          BIGSERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    threshold   REAL NOT NULL DEFAULT 0.5 CHECK (threshold BETWEEN 0 AND 1),
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE documents (
    id            BIGSERIAL PRIMARY KEY,
    owner_id      BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename      VARCHAR(255) NOT NULL,
    file_type     VARCHAR(10)  NOT NULL CHECK (file_type IN ('pdf', 'docx', 'txt')),
    file_size     BIGINT NOT NULL,
    storage_path  TEXT NOT NULL,
    content_hash  CHAR(64) NOT NULL,              -- SHA-256, chống upload trùng
    status        VARCHAR(20) NOT NULL DEFAULT 'uploaded'
                  CHECK (status IN ('uploaded', 'extracting', 'extracted', 'failed')),
    error_message TEXT,                           -- lý do khi status = 'failed'
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (owner_id, content_hash)
);

CREATE TABLE document_contents (
    document_id BIGINT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
    text        TEXT NOT NULL,
    title       VARCHAR(500),
    metadata    JSONB NOT NULL DEFAULT '{}'
);

-- Nhãn CHÍNH THỨC do người dùng xác nhận (ground truth)
CREATE TABLE document_labels (
    document_id  BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    label_id     BIGINT NOT NULL REFERENCES labels(id)    ON DELETE CASCADE,
    labeled_by   BIGINT REFERENCES users(id) ON DELETE SET NULL,
    labeled_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (document_id, label_id)
);
CREATE INDEX ix_document_labels_label_id ON document_labels (label_id);  -- tra ngược: label -> tài liệu

-- Phiên bản model
CREATE TABLE model_versions (
    id            BIGSERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    algorithm     VARCHAR(50)  NOT NULL,          -- vd: tfidf_logreg_ovr, llm_zero_shot
    params        JSONB NOT NULL DEFAULT '{}',
    artifact_path TEXT,                           -- file model đã lưu
    is_active     BOOLEAN NOT NULL DEFAULT FALSE, -- model đang dùng để dự đoán
    created_by    BIGINT REFERENCES users(id),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Chỉ cho phép một model active tại một thời điểm
CREATE UNIQUE INDEX one_active_model ON model_versions (is_active) WHERE is_active;

CREATE TABLE training_jobs (
    id               BIGSERIAL PRIMARY KEY,
    model_version_id BIGINT REFERENCES model_versions(id) ON DELETE SET NULL,
    status           VARCHAR(20) NOT NULL DEFAULT 'pending'
                     CHECK (status IN ('pending', 'running', 'done', 'failed')),
    config           JSONB NOT NULL DEFAULT '{}',
    error_message    TEXT,
    started_at       TIMESTAMPTZ,
    finished_at      TIMESTAMPTZ,
    created_by       BIGINT REFERENCES users(id),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Tài liệu nào thuộc tập train / val / test của job nào.
-- Giữ tập test cố định giữa các phiên bản để so sánh công bằng.
CREATE TABLE training_job_documents (
    training_job_id BIGINT NOT NULL REFERENCES training_jobs(id) ON DELETE CASCADE,
    document_id     BIGINT NOT NULL REFERENCES documents(id)     ON DELETE CASCADE,
    split           VARCHAR(10) NOT NULL CHECK (split IN ('train', 'val', 'test')),
    PRIMARY KEY (training_job_id, document_id)
);

-- Kết quả đánh giá. label_id NULL = chỉ số tổng (micro/macro)
CREATE TABLE model_metrics (
    id               BIGSERIAL PRIMARY KEY,
    model_version_id BIGINT NOT NULL REFERENCES model_versions(id) ON DELETE CASCADE,
    label_id         BIGINT REFERENCES labels(id) ON DELETE CASCADE,
    metric           VARCHAR(30) NOT NULL,        -- precision, recall, f1, micro_f1, macro_f1, hamming_loss
    value            REAL NOT NULL,
    support          INT,
    UNIQUE NULLS NOT DISTINCT (model_version_id, label_id, metric)
);

-- Dự đoán của AI (KHÔNG ghi đè document_labels)
CREATE TABLE predictions (
    id               BIGSERIAL PRIMARY KEY,
    document_id      BIGINT NOT NULL REFERENCES documents(id)      ON DELETE CASCADE,
    model_version_id BIGINT NOT NULL REFERENCES model_versions(id) ON DELETE CASCADE,
    label_id         BIGINT NOT NULL REFERENCES labels(id)         ON DELETE CASCADE,
    score            REAL NOT NULL CHECK (score BETWEEN 0 AND 1),
    is_predicted     BOOLEAN NOT NULL,            -- score >= threshold lúc dự đoán
    explanation      TEXT,                        -- lý do (từ khóa nổi bật / LLM)
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (document_id, model_version_id, label_id)
);
CREATE INDEX idx_predictions_document ON predictions (document_id);

-- Người dùng sửa label -> chờ duyệt trước khi đưa vào dữ liệu train
CREATE TABLE user_feedback (
    id            BIGSERIAL PRIMARY KEY,
    document_id   BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    label_id      BIGINT NOT NULL REFERENCES labels(id)    ON DELETE CASCADE,
    action        VARCHAR(10) NOT NULL CHECK (action IN ('add', 'remove')),
    submitted_by  BIGINT NOT NULL REFERENCES users(id),
    status        VARCHAR(10) NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewed_by   BIGINT REFERENCES users(id),
    reviewed_at   TIMESTAMPTZ,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_feedback_status ON user_feedback (status);

-- (Tùy chọn, giai đoạn RAG) chia tài liệu thành đoạn kèm embedding
-- CREATE TABLE document_chunks (
--     id          BIGSERIAL PRIMARY KEY,
--     document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
--     chunk_index INT NOT NULL,
--     text        TEXT NOT NULL,
--     embedding   vector(1536),   -- số chiều phụ thuộc model embedding
--     UNIQUE (document_id, chunk_index)
-- );
