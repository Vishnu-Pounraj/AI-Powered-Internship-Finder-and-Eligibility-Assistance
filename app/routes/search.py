import re

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.routes.internships import serialize_internship
from app.schemas.search import (
    RecommendRequest,
    SearchFilters,
    SearchMatchItem,
    SearchResponse,
    SemanticSearchRequest,
)
from app.services.eligibility import compute_final_score, evaluate_eligibility
from app.services.embeddings import aembed_text, get_embedding_model_name
from app.services.semantic_text import build_profile_semantic_fields
from app.services.vector_store import rank_documents

router = APIRouter(
    prefix="/search",
    tags=["Semantic Search"],
)


def _build_mongo_filter(filters: SearchFilters) -> dict:
    query: dict = {}
    if filters.active_only:
        query["is_active"] = True
    if filters.location:
        query["location"] = {"$regex": re.escape(filters.location.strip()), "$options": "i"}
    if filters.work_mode:
        query["work_mode"] = filters.work_mode
    if filters.domain:
        query["domain"] = {"$regex": re.escape(filters.domain.strip()), "$options": "i"}
    return query


async def _ensure_profile_embedding(profile: dict, db) -> list[float]:
    current_model = get_embedding_model_name()
    vec = profile.get("embedding")
    if (
        isinstance(vec, list)
        and len(vec) > 0
        and profile.get("embedding_model") == current_model
    ):
        return vec

    semantic_text, semantic_hash = build_profile_semantic_fields(profile)
    try:
        new_vec = await aembed_text(semantic_text)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Embedding model unavailable: {exc}",
        ) from exc

    await db.student_profiles.update_one(
        {"user_id": profile["user_id"]},
        {
            "$set": {
                "semantic_text": semantic_text,
                "semantic_hash": semantic_hash,
                "embedding": new_vec,
                "embedding_model": current_model,
            }
        },
    )
    return new_vec


async def _run_hybrid_search(
    *,
    mode: str,
    query_text: str | None,
    query_vec: list[float],
    profile: dict,
    filters: SearchFilters,
    limit: int,
    db,
) -> SearchResponse:
    mongo_filter = _build_mongo_filter(filters)
    candidates = await db.internships.find(mongo_filter).to_list(length=5000)

    ranked = rank_documents(query_vec, candidates, top_k=None)
    if not ranked and candidates:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "No internship embeddings found matching the current model. "
                "Run scripts/seed_internships.py or POST /internships/reindex."
            ),
        )

    matches: list[SearchMatchItem] = []
    for doc, sem_score in ranked:
        elig = evaluate_eligibility(profile, doc)
        if filters.only_eligible and elig.status != "eligible":
            continue
        final_score = compute_final_score(
            semantic_score=sem_score,
            skill_overlap_score=elig.skill_overlap_score,
            eligibility_score=elig.eligibility_score,
        )
        matches.append(
            SearchMatchItem(
                internship=serialize_internship(doc),
                semantic_score=round(sem_score, 4),
                final_score=final_score,
                eligibility=elig,
            )
        )

    matches.sort(key=lambda item: item.final_score, reverse=True)
    return SearchResponse(
        mode=mode,
        query=query_text,
        total_candidates=len(candidates),
        results=matches[:limit],
    )


@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    body: SemanticSearchRequest,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    profile = await db.student_profiles.find_one({"user_id": user["_id"]})
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your student profile first (/profile/create)",
        )

    try:
        query_vec = await aembed_text(body.query.strip())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Embedding model unavailable: {exc}",
        ) from exc

    return await _run_hybrid_search(
        mode="query",
        query_text=body.query.strip(),
        query_vec=query_vec,
        profile=profile,
        filters=body.filters,
        limit=body.limit,
        db=db,
    )


@router.post("/recommend", response_model=SearchResponse)
async def recommend_for_profile(
    body: RecommendRequest,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    profile = await db.student_profiles.find_one({"user_id": user["_id"]})
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your student profile first (/profile/create)",
        )

    profile_vec = await _ensure_profile_embedding(profile, db)
    return await _run_hybrid_search(
        mode="profile",
        query_text=None,
        query_vec=profile_vec,
        profile=profile,
        filters=body.filters,
        limit=body.limit,
        db=db,
    )
