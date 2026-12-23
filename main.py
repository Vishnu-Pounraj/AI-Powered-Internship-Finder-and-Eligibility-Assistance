from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.agent.llm import get_active_llm_label
from app.core.config import settings
from app.database.connection import close_mongo, connect_mongo, get_db
from app.routes import agent, applications, auth, eligibility, internships, profile, search

logger = logging.getLogger(__name__)


async def _ensure_indexes(db) -> None:
    try:
        await db.users.create_index("email", unique=True, name="uq_users_email")
        await db.student_profiles.create_index(
            "user_id", unique=True, name="uq_student_profiles_user_id"
        )
        await db.internships.create_index("is_active", name="idx_internships_active")
        await db.internships.create_index("domain", name="idx_internships_domain")
        await db.internships.create_index("work_mode", name="idx_internships_work_mode")
        await db.internships.create_index("location", name="idx_internships_location")
        await db.internships.create_index(
            [("company", 1), ("title", 1)],
            unique=True,
            name="uq_internships_company_title",
        )
        await db.applications.create_index(
            [("user_id", 1), ("internship_id", 1)],
            unique=True,
            name="uq_applications_user_internship",
        )
        await db.agent_runs.create_index(
            [("user_id", 1), ("created_at", -1)],
            name="idx_agent_runs_user_created",
        )
    except PyMongoError:
        logger.exception("Failed to ensure MongoDB indexes during startup")
        raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_mongo()
    db = get_db()
    app.state.db = db

    await _ensure_indexes(db)

    try:
        yield
    finally:
        await close_mongo()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Backend API for AI-Powered Internship Finder and Eligibility Assistance "
        "using hybrid semantic search (local SentenceTransformers + NumPy cosine similarity) "
        "and deterministic eligibility rules."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(internships.router)
app.include_router(search.router)
app.include_router(eligibility.router)
app.include_router(applications.router)
app.include_router(agent.router)


@app.get("/", tags=["System"])
async def home():
    return {
        "message": f"{settings.APP_NAME} API is running",
        "version": settings.APP_VERSION,
        "embedding_model": settings.EMBEDDING_MODEL,
        "llm_provider": settings.LLM_PROVIDER,
        "active_llm": get_active_llm_label(),
    }


@app.get("/health", tags=["System"])
async def health():
    db = getattr(app.state, "db", None) or get_db()
    try:
        await db.command("ping")
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc

    return {"status": "ok"}
