from app.schemas.search import EligibilityExplanationResponse, EligibilityResult


def generate_grounded_explanation(
    profile: dict,
    internship: dict,
    eligibility: EligibilityResult,
    semantic_score: float | None = None,
) -> EligibilityExplanationResponse:
    """
    Generate a concise, factual eligibility explanation and action plan strictly
    grounded in the student's profile, the internship record, and the rule-engine output.

    No external API key is required. You can swap or augment this function with an LLM
    later using the exact same EligibilityExplanationResponse contract.
    """
    title = internship.get("title", "this internship")
    company = internship.get("company", "the company")
    gap = eligibility.skill_gap

    strengths: list[str] = []
    gaps: list[str] = []
    action_plan: list[str] = []

    for check in eligibility.checks:
        if check.passed is True:
            strengths.append(f"{check.rule}: {check.reason}")
        elif check.passed is False:
            gaps.append(f"{check.rule}: {check.reason}")
        else:
            gaps.append(f"{check.rule}: {check.reason}")
            action_plan.append(f"Update your profile with your {check.rule.replace('_', ' ')}.")

    if gap.matched_required:
        strengths.append(
            f"Matches {len(gap.matched_required)} required skill(s): "
            f"{', '.join(gap.matched_required)}."
        )
    if gap.matched_preferred:
        strengths.append(
            f"Bonus match on preferred skill(s): {', '.join(gap.matched_preferred)}."
        )

    projects = profile.get("projects") or []
    if projects and gap.matched_required:
        matched_lower = {s.lower() for s in gap.matched_required}
        relevant = [
            p.get("title")
            for p in projects
            if isinstance(p, dict)
            and any(str(t).lower() in matched_lower for t in (p.get("technologies") or []))
            and p.get("title")
        ]
        if relevant:
            strengths.append(f"Relevant project(s) to highlight: {', '.join(relevant[:3])}.")

    if gap.missing_required:
        gaps.append(f"Missing required skill(s): {', '.join(gap.missing_required)}.")
        action_plan.append(
            f"Prioritize learning {', '.join(gap.missing_required[:3])} and build a small "
            f"demo project to showcase them."
        )
    if gap.missing_preferred:
        action_plan.append(
            f"Optional boost: gain familiarity with {', '.join(gap.missing_preferred[:2])}."
        )

    if eligibility.status == "eligible":
        explanation = (
            f"You are eligible for {title} at {company}. You satisfy all stated academic "
            f"requirements and already cover the required skills."
        )
        action_plan.insert(
            0,
            "Tailor your resume around the matched skills and projects, then apply before the deadline.",
        )
    elif eligibility.status == "partially_eligible":
        explanation = (
            f"You meet all academic eligibility rules for {title} at {company}, "
            f"but you are missing {len(gap.missing_required)} required skill(s). "
            f"Bridging these gaps will make your application competitive."
        )
    elif eligibility.status == "needs_review":
        explanation = (
            f"Your eligibility for {title} at {company} cannot be confirmed yet because "
            f"some required profile details are missing."
        )
    else:
        explanation = (
            f"You are currently not eligible for {title} at {company} based on strict "
            f"criteria listed by the employer. Review the unmet requirements below and "
            f"focus on similar roles where you pass all hard filters."
        )
        action_plan.append(
            "Use /search/recommend with filters.only_eligible=true to prioritize matching roles you qualify for."
        )

    if semantic_score is not None:
        explanation += f" Semantic relevance score: {semantic_score:.2f}."

    if not action_plan:
        action_plan.append("Review the full job description and submit your application.")

    return EligibilityExplanationResponse(
        internship_id=str(internship.get("_id", "")),
        title=title,
        company=company,
        status=eligibility.status,
        semantic_score=round(semantic_score, 4) if semantic_score is not None else None,
        explanation=explanation,
        strengths=strengths,
        gaps=gaps,
        action_plan=action_plan,
        generated_by="grounded-template",
    )
