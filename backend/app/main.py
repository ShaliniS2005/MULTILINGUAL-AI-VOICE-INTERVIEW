"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.database import check_db_health, close_mongo_client, ensure_indexes
from app.routers import admin, auth, interviews, results, resumes, speech


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_indexes()
    except PyMongoError:
        # Allow app startup even if MongoDB is temporarily unreachable; /api/health reports status.
        pass
    yield
    close_mongo_client()


settings = get_settings()
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(PyMongoError)
async def mongo_exception_handler(request: Request, exc: PyMongoError):
    return JSONResponse(
        status_code=503,
        content={"detail": f"Database service error: {str(exc)}"},
    )


@app.get("/api/health")
def health_check():
    db_ok, db_msg = check_db_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_msg,
        "service": settings.APP_NAME,
    }


app.include_router(auth.router)
app.include_router(resumes.router)
app.include_router(interviews.router)
app.include_router(results.router)
app.include_router(speech.router)
app.include_router(admin.router)
