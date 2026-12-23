from datetime import datetime, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.schemas.profile import StudentProfileCreate, StudentProfileResponse
from app.services.embeddings import aembed_text, get_embedding_model_name
from app.services.semantic_text import build_profile_semantic_fields

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/profile",
    tags=["Student Profile"],
)


class ProfileMessageResponse(BaseModel):
    message: str
    semantic_hash: str
    embedded: bool


def _serialize_profile(doc: dict) -> StudentProfileResponse:
    has_embedding = isinstance(doc.get("embedding"), list) and len(doc["embedding"]) > 0
    return StudentProfileResponse(
        user_id=doc["user_id"],
        full_name=doc["full_name"],
        phone=doc.get("phone"),
        location=doc["location"],
        education=doc["education"],
        skills=doc.get("skills", []),
        projects=doc.get("projects", []),
        certifications=doc.get("certifications", []),
        preferred_domains=doc.get("preferred_domains", []),
        experience_level=doc.get("experience_level", "Fresher"),
        semantic_text=doc.get("semantic_text", ""),
        semantic_hash=doc.get("semantic_hash", ""),
        embedding_model=doc.get("embedding_model"),
        has_embedding=has_embedding,
        updated_at=doc["updated_at"],
    )


async def _try_embed(text: str) -> tuple[list[float] | None, str | None]:
    try:
        vec = await aembed_text(text)
        return vec, get_embedding_model_name()
    except Exception as exc:
        logger.warning("Skipping profile embedding (model unavailable): %s", exc)
        return None, None


@router.post(
    "/create",
    response_model=ProfileMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(
    data: StudentProfileCreate,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    now = datetime.now(timezone.utc)
    payload = data.model_dump()
    semantic_text, semantic_hash = build_profile_semantic_fields(payload)
    embedding, embedding_model = await _try_embed(semantic_text)

    profile = {
        **payload,
        "user_id": user["_id"],
        "semantic_text": semantic_text,
        "semantic_hash": semantic_hash,
        "embedding": embedding,
        "embedding_model": embedding_model,
        "created_at": now,
        "updated_at": now,
    }

    try:
        await db.student_profiles.insert_one(profile)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student profile already exists",
        )

    return ProfileMessageResponse(
        message="Student profile created successfully",
        semantic_hash=semantic_hash,
        embedded=embedding is not None,
    )


@router.get("/me", response_model=StudentProfileResponse)
async def get_profile(
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    profile = await db.student_profiles.find_one(
        {"user_id": user["_id"]},
        projection={"_id": 0},
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found",
        )

    return _serialize_profile(profile)


@router.put("/update", response_model=ProfileMessageResponse)
async def update_profile(
    data: StudentProfileCreate,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    existing = await db.student_profiles.find_one({"user_id": user["_id"]})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your profile first",
        )

    payload = data.model_dump()
    semantic_text, semantic_hash = build_profile_semantic_fields(payload)

    # Smart caching: only re-embed if semantic_hash changed or no vector exists yet
    current_model = get_embedding_model_name()
    needs_embed = (
        existing.get("semantic_hash") != semantic_hash
        or not isinstance(existing.get("embedding"), list)
        or len(existing.get("embedding") or []) == 0
        or existing.get("embedding_model") != current_model
    )

    update_fields = {
        **payload,
        "semantic_text": semantic_text,
        "semantic_hash": semantic_hash,
        "updated_at": datetime.now(timezone.utc),
    }

    embedded = False
    if needs_embed:
        embedding, embedding_model = await _try_embed(semantic_text)
        update_fields["embedding"] = embedding
        update_fields["embedding_model"] = embedding_model
        embedded = embedding is not None
    else:
        embedded = True

    await db.student_profiles.update_one(
        {"user_id": user["_id"]},
        {"$set": update_fields},
    )

    return ProfileMessageResponse(
        message="Profile updated successfully",
        semantic_hash=semantic_hash,
        embedded=embedded,
    )
