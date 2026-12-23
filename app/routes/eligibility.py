from fastapi import APIRouter, Depends, HTTPException, status

from app.agent.llm import polish_coach_summary
from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.schemas.search import (
    EligibilityCheckResponse,
    EligibilityExplanationResponse,
)
from app.services.assistant import generate_grounded_explanation
from app.services.eligibility import evaluate_eligibility
from app.services.vector_store import cosine_similarity_batch

router = APIRouter(
    prefix="/eligibility",
    tags=["Eligibility Assistance"],
)


async def _load_profile_and_internship(user: dict, internship_id: str, db):
    profile = await db.student_profiles.find_one({"user_id": user["_id"]})
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your student profile first (/profile/create)",
        )

    internship = await db.internships.find_one({"_id": internship_id})
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found",
        )
    return profile, internship


@router.get("/check/{internship_id}", response_model=EligibilityCheckResponse)
async def check_eligibility(
    internship_id: str,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    profile, internship = await _load_profile_and_internship(user, internship_id, db)
    result = evaluate_eligibility(profile, internship)
    return EligibilityCheckResponse(
        internship_id=str(internship["_id"]),
        title=internship["title"],
        company=internship["company"],
        eligibility=result,
    )


@router.get("/explain/{internship_id}", response_model=EligibilityExplanationResponse)
async def explain_eligibility(
    internship_id: str,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    profile, internship = await _load_profile_and_internship(user, internship_id, db)
    result = evaluate_eligibility(profile, internship)

    semantic_score: float | None = None
    p_vec = profile.get("embedding")
    i_vec = internship.get("embedding")
    if (
        isinstance(p_vec, list)
        and isinstance(i_vec, list)
        and len(p_vec) > 0
        and len(p_vec) == len(i_vec)
    ):
        semantic_score = float(cosine_similarity_batch(p_vec, [i_vec])[0])

    base = generate_grounded_explanation(
        profile=profile,
        internship=internship,
        eligibility=result,
        semantic_score=semantic_score,
    )

    facts = "\n".join(
        [
            f"- Internship: {base.title} at {base.company}",
            f"- Status: {base.status}",
            f"- Semantic score: {f'{semantic_score:.2f}' if semantic_score is not None else 'N/A'}",
            f"- Strengths: {'; '.join(base.strengths) if base.strengths else 'None'}",
            f"- Gaps: {'; '.join(base.gaps) if base.gaps else 'None'}",
            f"- Suggested actions: {'; '.join(base.action_plan) if base.action_plan else 'None'}",
        ]
    )
    polished, mode = await polish_coach_summary(
        goal=f"Explain my eligibility and next steps for {base.title} at {base.company}.",
        grounded_facts=facts,
        fallback_summary=base.explanation,
    )
    base.explanation = polished
    base.generated_by = mode
    return base
