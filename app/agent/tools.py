from datetime import datetime, timezone
import re
from uuid import uuid4

from fastapi import HTTPException, status

from app.schemas.search import (
    EligibilityExplanationResponse,
    EligibilityResult,
    SearchFilters,
)
from app.services.assistant import generate_grounded_explanation
from app.services.eligibility import evaluate_eligibility
from app.services.embeddings import aembed_text
from app.services.vector_store import rank_documents


async def tool_get_profile(db, user_id: str) -> dict:
    """Tool: fetch the authenticated student's profile from MongoDB."""
    profile = await db.student_profiles.find_one({"user_id": user_id})
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your student profile first (/profile/create)",
        )
    return profile


def _mongo_filter(filters: SearchFilters) -> dict:
    query: dict = {}
    if filters.active_only:
        query["is_active"] = True
    if filters.location:
        query["location"] = {
            "$regex": re.escape(filters.location.strip()),
            "$options": "i",
        }
    if filters.work_mode:
        query["work_mode"] = filters.work_mode
    if filters.domain:
        query["domain"] = {
            "$regex": re.escape(filters.domain.strip()),
            "$options": "i",
        }
    return query


async def tool_search_internships(
    db,
    *,
    query_text: str,
    filters: SearchFilters,
    top_k: int = 12,
) -> list[tuple[dict, float]]:
    """Tool: semantic vector search with MongoDB metadata pre-filters."""
    candidates = await db.internships.find(_mongo_filter(filters)).to_list(length=5000)
    if not candidates:
        return []

    try:
        query_vec = await aembed_text(query_text)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Embedding model unavailable: {exc}",
        ) from exc

    ranked = rank_documents(query_vec, candidates, top_k=top_k)
    if not ranked:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "No internship embeddings found matching the current model. "
                "Run scripts/seed_internships.py or POST /internships/reindex."
            ),
        )
    return ranked


def tool_check_eligibility(profile: dict, internship: dict) -> EligibilityResult:
    """Tool: strict deterministic eligibility check (never performed by an LLM)."""
    return evaluate_eligibility(profile, internship)


def tool_explain_match(
    profile: dict,
    internship: dict,
    eligibility: EligibilityResult,
    semantic_score: float,
) -> EligibilityExplanationResponse:
    """Tool: grounded factual strengths, gaps, and base action plan."""
    return generate_grounded_explanation(
        profile=profile,
        internship=internship,
        eligibility=eligibility,
        semantic_score=semantic_score,
    )


async def tool_upsert_application(
    db,
    *,
    user_id: str,
    internship: dict,
    app_status: str = "shortlisted",
    note: str | None = None,
    source: str = "agent",
) -> dict:
    """Tool: idempotently shortlist/save an internship into the applications tracker."""
    now = datetime.now(timezone.utc)
    internship_id = str(internship["_id"])
    existing = await db.applications.find_one(
        {"user_id": user_id, "internship_id": internship_id}
    )

    if existing:
        await db.applications.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "note": note if note is not None else existing.get("note"),
                    "updated_at": now,
                }
            },
        )
        return await db.applications.find_one({"_id": existing["_id"]})

    doc = {
        "_id": str(uuid4()),
        "user_id": user_id,
        "internship_id": internship_id,
        "internship_title": internship["title"],
        "company": internship["company"],
        "location": internship["location"],
        "work_mode": internship.get("work_mode", "hybrid"),
        "apply_url": internship.get("apply_url"),
        "deadline": internship.get("deadline"),
        "status": app_status,
        "note": note,
        "source": source,
        "created_at": now,
        "updated_at": now,
    }
    await db.applications.insert_one(doc)
    return doc
