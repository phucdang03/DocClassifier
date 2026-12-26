import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app import models  # noqa: F401  (đăng ký model vào metadata)
from app.api.deps import DbSession
from app.api.routes import (
    agent,
    annotations,
    answers,
    auth,
    datasets,
    deployment,
    document_labels,
    documents,
    feedback,
    label_sets,
    labels,
    plans,
    predictions,
    semantic,
    training,
)
from app.core.config import settings
from app.core.database import get_session_factory
from app.services import e5, telemetry
from app.services import semantic as indexing
from app.services.documents import recover_expired, run_extraction
from app.services.jobs import run_training


def _recover(factory):
    with factory() as db:
        if settings.lab_log_group:
            telemetry.queue_age(db)
        count = recover_expired(db)
        if count:
            logging.getLogger(__name__).warning("Đã thu hồi %d tác vụ quá hạn", count)


@asynccontextmanager
async def lifespan(app: FastAPI):
    provider = app.dependency_overrides.get(get_session_factory, get_session_factory)
    factory = provider()
    stop = asyncio.Event()

    async def monitor():
        while True:
            try:
                await asyncio.wait_for(stop.wait(), timeout=60)
                return
            except TimeoutError:
                pass
            try:
                await asyncio.to_thread(_recover, factory)
            except Exception:
                logging.getLogger(__name__).exception("Không thể kiểm tra tác vụ quá hạn")

    await asyncio.to_thread(_recover, factory)

    async def worker(step):
        while not stop.is_set():
            try:
                if await asyncio.to_thread(step, factory):
                    continue
            except Exception:
                logging.getLogger(__name__).exception("Worker chưa hoàn tất tác vụ")
            try:
                await asyncio.wait_for(stop.wait(), timeout=1)
            except TimeoutError:
                pass

    tasks = [asyncio.create_task(monitor())]
    app.state.encoder = None
    if settings.e5_dir:
        try:
            with factory() as db:
                if db.get_bind().dialect.name == "postgresql" and not indexing.distance_available(
                    db
                ):
                    raise RuntimeError("pgvector unavailable")
            app.state.encoder = await asyncio.to_thread(e5.load, settings.e5_dir)
        except Exception:
            logging.getLogger(__name__).warning(
                "Không thể bật E5. Kiểm tra pgvector và mô hình cục bộ."
            )
        if app.state.encoder and not settings.inline_extraction:
            tasks.append(asyncio.create_task(worker(lambda f: indexing.step(f, app.state.encoder))))
    if not settings.inline_extraction:
        tasks.extend(asyncio.create_task(worker(step)) for step in (run_extraction, run_training))
    try:
        yield
    finally:
        stop.set()
        await asyncio.gather(*tasks)


app = FastAPI(title="DocClassifier API", lifespan=lifespan)
app.middleware("http")(telemetry.observe)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    if request.url.path.startswith("/api/auth/"):
        return JSONResponse(
            status_code=422,
            content={"detail": "Kiểm tra email, mã và mật khẩu (8 ký tự trở lên, tối đa 72 byte)."},
        )
    return await request_validation_exception_handler(request, exc)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(annotations.router, prefix="/api")
app.include_router(agent.router, prefix="/api")
app.include_router(answers.router, prefix="/api")
app.include_router(datasets.router, prefix="/api")
app.include_router(deployment.router, prefix="/api")
app.include_router(plans.router, prefix="/api")
app.include_router(predictions.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")
app.include_router(training.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(label_sets.router, prefix="/api")
app.include_router(labels.router, prefix="/api")
app.include_router(semantic.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(document_labels.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(db: DbSession):
    """Check database connectivity and the schema used by feedback."""
    try:
        db.execute(select(models.TrainingJob.id).limit(0))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Cơ sở dữ liệu chưa sẵn sàng") from exc
    return {"status": "ready"}
