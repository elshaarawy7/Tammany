from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core import error_handler
from app.core.config import settings
from app.db.database import init_db
from app.routers import chat

API_V1_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    try:
        yield
    finally:
        pipeline = getattr(app.state, "rag_pipeline", None)
        if pipeline is not None:
            pipeline.vector_store.close()
            app.state.rag_pipeline = None


app = FastAPI(title="Tammany Medical AI Chatbot & RAG API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(error_handler.ApiError, error_handler.api_error_handler)
app.add_exception_handler(RequestValidationError, error_handler.validation_error_handler)
app.add_exception_handler(StarletteHTTPException, error_handler.http_error_handler)

app.include_router(chat.router, prefix=API_V1_PREFIX)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "tammany-medical-ai"}
