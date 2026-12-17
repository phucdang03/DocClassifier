> Ghi chú lịch sử của bản 0004. Bản 0005 thay đổi kiểm tra bộ nhãn và cách nhập CMU. Xem [hướng dẫn mới](documents.md).

# Database refactor 0004

## Upgrade
Back up PostgreSQL and storage first. From backend, with DATABASE_URL and SECRET_KEY configured and dependencies installed: `alembic current`, `alembic upgrade head`, `alembic current`, `pytest -q`. For Docker use the backend service with `docker compose run --rm backend alembic upgrade head` (check service name/config first). Do not run schema.legacy.sql. Migration preserves label IDs and document-label rows; all existing labels enter Default (id=1). Existing case-insensitive duplicates or invalid thresholds will cause migration to fail; inspect and resolve explicitly before retrying. Downgrade intentionally blocked: restore backup instead.

## API
GET/POST /api/label-sets (POST admin); POST /api/labels accepts label_set_id (default 1); GET /api/labels?label_set_id=2. GET/PUT /api/documents/{id}/labels?label_set_id=2 reads/replaces only that set. Without parameter the old whole-document replacement semantics remain, including empty list clearing all labels. CMU importer continues using Default. Label threshold is retained for compatibility; model-specific thresholds belong to model_version_labels. DocumentLabel retains its normalized two-column key; set membership is derived from Label.

## ML metadata
Dataset -> DatasetVersion -> DatasetItem -> DatasetItemLabel. Items store text and label name snapshots and split. ModelVersion references a dataset version and LabelSet; ModelVersionLabel stores class index and threshold. Partial unique index limits active models to one per set. Referenced documents and labels cannot be deleted. Dataset/model APIs, annotation completion, frozen-version enforcement, cross-set consistency validation, training, prediction, workspace isolation and artifact storage are NOT implemented in this increment. Do not treat the new tables as a complete training workflow; implement service validation and immutable snapshots before enabling writes. Existing labels are global as before.

## Verification
Python compilation and isolated SQLite ORM smoke test passed (default set, duplicate name rules). Full pytest blocked by missing bcrypt; PostgreSQL migration execution not verified (missing psycopg/server). New tests included but not executed through pytest.
