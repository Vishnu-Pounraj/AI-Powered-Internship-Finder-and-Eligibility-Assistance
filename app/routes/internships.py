from datetime import datetime, timezone
import logging
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.core.dependencies import require_admin
from app.database.connection import get_db
from app.schemas.internship import (
    InternshipCreate,
    InternshipListResponse,
    InternshipResponse,
    WorkMode,
)
from app.services.embeddings import aembed_text, aembed_texts, get_embedding_model_name
from app.services.semantic_text import build_internship_semantic_fields

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/internships",
    tags=["Internships"],
)


class ReindexResponse(BaseModel):
    total: int
    embedded: int
    skipped_unchanged: int


def serialize_internship(doc: dict) -> InternshipResponse:
    has_embedding = isinstance(doc.get("embedding"), list) and len(doc["embedding"]) > 0
    return InternshipResponse(
        id=str(doc["_id"]),
        title=doc["title"],
        company=doc["company"],
        location=doc["location"],
        work_mode=doc.get("work_mode", "hybrid"),
        domain=doc["domain"],
        description=doc["description"],
        required_skills=doc.get("required_skills", []),
        preferred_skills=doc.get("preferred_skills", []),
        eligibility=doc.get("eligibility", {}),
        stipend=doc.get("stipend"),
        duration=doc.get("duration"),
        apply_url=doc.get("apply_url"),
        deadline=doc.get("deadline"),
        is_active=doc.get("is_active", True),
        semantic_text=doc.get("semantic_text", ""),
        semantic_hash=doc.get("semantic_hash", ""),
        embedding_model=doc.get("embedding_model"),
        has_embedding=has_embedding,
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def _try_embed(text: str) -> tuple[list[float] | None, str | None]:
    try:
        vec = await aembed_text(text)
        return vec, get_embedding_model_name()
    except Exception as exc:
        logger.warning("Skipping internship embedding (model unavailable): %s", exc)
        return None, None


@router.get("", response_model=InternshipListResponse)
async def list_internships(
    location: str | None = Query(default=None),
    work_mode: WorkMode | None = Query(default=None),
    domain: str | None = Query(default=None),
    graduation_year: int | None = Query(default=None, ge=2020, le=2035),
    max_min_cgpa: float | None = Query(default=None, ge=0.0, le=10.0),
    active_only: bool = Query(default=True),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db=Depends(get_db),
):
    query: dict = {}
    if active_only:
        query["is_active"] = True
    if location:
        query["location"] = {"$regex": re.escape(location.strip()), "$options": "i"}
    if work_mode:
        query["work_mode"] = work_mode
    if domain:
        query["domain"] = {"$regex": re.escape(domain.strip()), "$options": "i"}
    if graduation_year is not None:
        query["$or"] = [
            {"eligibility.graduation_years": {"$size": 0}},
            {"eligibility.graduation_years": graduation_year},
        ]
    if max_min_cgpa is not None:
        cgpa_clause = {
            "$or": [
                {"eligibility.min_cgpa": None},
                {"eligibility.min_cgpa": {"$lte": max_min_cgpa}},
            ]
        }
        if "$and" in query:
            query["$and"].append(cgpa_clause)
        elif "$or" in query:
            existing_or = query.pop("$or")
            query["$and"] = [{"$or": existing_or}, cgpa_clause]
        else:
            query.update(cgpa_clause)

    total = await db.internships.count_documents(query)
    cursor = db.internships.find(query).sort("created_at", -1).skip(skip).limit(limit)
    docs = await cursor.to_list(length=limit)

    return InternshipListResponse(
        total=total,
        skip=skip,
        limit=limit,
        items=[serialize_internship(d) for d in docs],
    )


@router.get("/{internship_id}", response_model=InternshipResponse)
async def get_internship(internship_id: str, db=Depends(get_db)):
    doc = await db.internships.find_one({"_id": internship_id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found",
        )
    return serialize_internship(doc)


@router.post(
    "",
    response_model=InternshipResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_internship(
    data: InternshipCreate,
    admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    now = datetime.now(timezone.utc)
    payload = data.model_dump()
    semantic_text, semantic_hash = build_internship_semantic_fields(payload)
    embedding, embedding_model = await _try_embed(semantic_text)

    doc = {
        "_id": str(uuid4()),
        **payload,
        "semantic_text": semantic_text,
        "semantic_hash": semantic_hash,
        "embedding": embedding,
        "embedding_model": embedding_model,
        "created_by": admin["_id"],
        "created_at": now,
        "updated_at": now,
    }

    await db.internships.insert_one(doc)
    return serialize_internship(doc)


@router.put("/{internship_id}", response_model=InternshipResponse)
async def update_internship(
    internship_id: str,
    data: InternshipCreate,
    admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    existing = await db.internships.find_one({"_id": internship_id})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found",
        )

    payload = data.model_dump()
    semantic_text, semantic_hash = build_internship_semantic_fields(payload)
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

    if needs_embed:
        embedding, embedding_model = await _try_embed(semantic_text)
        update_fields["embedding"] = embedding
        update_fields["embedding_model"] = embedding_model

    await db.internships.update_one({"_id": internship_id}, {"$set": update_fields})
    updated = await db.internships.find_one({"_id": internship_id})
    return serialize_internship(updated)


@router.delete("/{internship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_internship(
    internship_id: str,
    admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    result = await db.internships.delete_one({"_id": internship_id})
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found",
        )


@router.post("/reindex", response_model=ReindexResponse)
async def reindex_internships(
    force: bool = Query(default=False),
    admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    """Regenerate missing or stale internship embeddings in a batch."""
    docs = await db.internships.find({}).to_list(length=5000)
    current_model = get_embedding_model_name()

    to_embed_docs: list[dict] = []
    to_embed_texts: list[str] = []
    to_embed_hashes: list[str] = []
    skipped = 0

    for doc in docs:
        sem_text, sem_hash = build_internship_semantic_fields(doc)
        has_vec = isinstance(doc.get("embedding"), list) and len(doc["embedding"]) > 0
        unchanged = (
            not force
            and has_vec
            and doc.get("semantic_hash") == sem_hash
            and doc.get("embedding_model") == current_model
        )
        if unchanged:
            skipped += 1
            continue
        to_embed_docs.append(doc)
        to_embed_texts.append(sem_text)
        to_embed_hashes.append(sem_hash)

    if to_embed_texts:
        try:
            vectors = await aembed_texts(to_embed_texts)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Embedding model unavailable: {exc}",
            ) from exc

        now = datetime.now(timezone.utc)
        for doc, sem_text, sem_hash, vec in zip(
            to_embed_docs, to_embed_texts, to_embed_hashes, vectors
        ):
            await db.internships.update_one(
                {"_id": doc["_id"]},
                {
                    "$set": {
                        "semantic_text": sem_text,
                        "semantic_hash": sem_hash,
                        "embedding": vec,
                        "embedding_model": current_model,
                        "updated_at": now,
                    }
                },
            )

    return ReindexResponse(
        total=len(docs),
        embedded=len(to_embed_docs),
        skipped_unchanged=skipped,
    )
