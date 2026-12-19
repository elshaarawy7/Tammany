import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core import error_handler
from app.core.config import settings
from app.db.database import init_db
from app.rag.ingest import ensure_corpus_indexed
from app.rag.pipeline import MedicalRagPipeline
from app.routers import chat

logger = logging.getLogger("tammany.startup")

for _name in ("tammany.startup", "tammany.ingest"):
    _log = logging.getLogger(_name)
    if not _log.handlers:
        _handler = logging.StreamHandler()
        _handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        _log.addHandler(_handler)
        _log.setLevel(logging.INFO)
        _log.propagate = False

API_V1_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    ingest_task: asyncio.Task | None = None
    if settings.AUTO_INGEST_ON_STARTUP:
        try:
            pipeline = MedicalRagPipeline(cfg=settings)
        except Exception:
            logger.exception("Auto-ingest disabled: could not initialise the RAG pipeline")
        else:
            app.state.rag_pipeline = pipeline
            ingest_task = asyncio.create_task(
                ensure_corpus_indexed(
                    embedder=pipeline.embedder,
                    vector_store=pipeline.vector_store,
                    cfg=settings,
                )
            )
    try:
        yield
    finally:
        if ingest_task is not None and not ingest_task.done():
            ingest_task.cancel()
            try:
                await ingest_task
            except asyncio.CancelledError:
                pass
        pipeline = getattr(app.state, "rag_pipeline", None)
        if pipeline is not None:
            pipeline.vector_store.close()
            app.state.rag_pipeline = None


app = FastAPI(title="Tammany Medical AI Chatbot & RAG API", lifespan=lifespan)

allow_credentials = "*" not in settings.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(error_handler.ApiError, error_handler.api_error_handler)
app.add_exception_handler(RequestValidationError, error_handler.validation_error_handler)
app.add_exception_handler(StarletteHTTPException, error_handler.http_error_handler)

app.include_router(chat.router, prefix=API_V1_PREFIX)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "tammany-medical-ai", "env": settings.APP_ENV}
