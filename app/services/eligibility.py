import re

from app.schemas.search import EligibilityResult, RuleCheck, SkillGap

_DEGREE_ALIASES = {
    "btech": "b.tech",
    "b.tech": "b.tech",
    "bacheloroftechnology": "b.tech",
    "be": "b.e",
    "b.e": "b.e",
    "b.e.": "b.e",
    "bachelorofengineering": "b.e",
    "bsc": "b.sc",
    "b.sc": "b.sc",
    "bca": "bca",
    "mca": "mca",
    "mtech": "m.tech",
    "m.tech": "m.tech",
    "msc": "m.sc",
    "m.sc": "m.sc",
}

_DEPT_ALIASES = {
    "cse": "cse",
    "cs": "cse",
    "computerscience": "cse",
    "computerscienceengineering": "cse",
    "computerscienceandengineering": "cse",
    "it": "it",
    "informationtechnology": "it",
    "aids": "ai&ds",
    "ai&ds": "ai&ds",
    "artificialintelligenceanddatascience": "ai&ds",
    "aiml": "ai&ml",
    "ai&ml": "ai&ml",
    "artificialintelligenceandmachinelearning": "ai&ml",
    "ece": "ece",
    "electronicsandcommunication": "ece",
    "electronicsandcommunicationengineering": "ece",
    "eee": "eee",
    "data": "ds",
    "ds": "ds",
    "datascience": "ds",
}

_SKILL_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "postgres": "postgresql",
    "node": "node.js",
    "nodejs": "node.js",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "sklearn": "scikit-learn",
    "mongo": "mongodb",
    "k8s": "kubernetes",
    "tf": "tensorflow",
    "ml": "machine learning",
    "dl": "deep learning",
    "rest api": "rest apis",
    "restful apis": "rest apis",
}


def _compact(value: str) -> str:
    return re.sub(r"[^a-z0-9&]+", "", value.strip().lower())


def _normalize_degree(value: str) -> str:
    key = _compact(value)
    return _DEGREE_ALIASES.get(key, key)


def _normalize_dept(value: str) -> str:
    key = _compact(value)
    return _DEPT_ALIASES.get(key, key)


def _normalize_skill(value: str) -> str:
    cleaned = " ".join(value.strip().lower().split())
    return _SKILL_ALIASES.get(cleaned, cleaned)


def _collect_student_skills(profile: dict) -> dict[str, str]:
    """Return mapping of normalized_skill -> display label from skills + project techs."""
    skill_map: dict[str, str] = {}
    for raw in profile.get("skills") or []:
        if isinstance(raw, str) and raw.strip():
            skill_map[_normalize_skill(raw)] = raw.strip()
    for proj in profile.get("projects") or []:
        if isinstance(proj, dict):
            for raw in proj.get("technologies") or []:
                if isinstance(raw, str) and raw.strip():
                    norm = _normalize_skill(raw)
                    skill_map.setdefault(norm, raw.strip())
    return skill_map


def _diff_skills(student_skills: dict[str, str], required: list[str]) -> tuple[list[str], list[str]]:
    matched: list[str] = []
    missing: list[str] = []
    seen: set[str] = set()
    for skill in required:
        if not isinstance(skill, str) or not skill.strip():
            continue
        norm = _normalize_skill(skill)
        if norm in seen:
            continue
        seen.add(norm)
        if norm in student_skills:
            matched.append(skill.strip())
        else:
            missing.append(skill.strip())
    return matched, missing


def evaluate_eligibility(profile: dict, internship: dict) -> EligibilityResult:
    """
    Deterministically evaluate whether a student profile meets an internship's
    eligibility criteria and compute the skill gap breakdown.
    """
    education = profile.get("education") or {}
    criteria = internship.get("eligibility") or {}
    checks: list[RuleCheck] = []

    # 1. Degree check
    allowed_degrees = criteria.get("allowed_degrees") or []
    student_degree = str(education.get("degree") or "").strip()
    if allowed_degrees:
        allowed_norm = {_normalize_degree(d) for d in allowed_degrees}
        if not student_degree:
            checks.append(
                RuleCheck(
                    rule="degree",
                    passed=None,
                    required=", ".join(allowed_degrees),
                    actual="Not provided",
                    reason="Add your degree to verify this requirement.",
                )
            )
        else:
            ok = _normalize_degree(student_degree) in allowed_norm
            checks.append(
                RuleCheck(
                    rule="degree",
                    passed=ok,
                    required=", ".join(allowed_degrees),
                    actual=student_degree,
                    reason=(
                        "Your degree is eligible."
                        if ok
                        else f"Requires one of: {', '.join(allowed_degrees)}."
                    ),
                )
            )

    # 2. Department check
    allowed_depts = criteria.get("allowed_departments") or []
    student_dept = str(education.get("department") or "").strip()
    if allowed_depts:
        allowed_norm = {_normalize_dept(d) for d in allowed_depts}
        if not student_dept:
            checks.append(
                RuleCheck(
                    rule="department",
                    passed=None,
                    required=", ".join(allowed_depts),
                    actual="Not provided",
                    reason="Add your department to verify this requirement.",
                )
            )
        else:
            ok = _normalize_dept(student_dept) in allowed_norm
            checks.append(
                RuleCheck(
                    rule="department",
                    passed=ok,
                    required=", ".join(allowed_depts),
                    actual=student_dept,
                    reason=(
                        "Your department is eligible."
                        if ok
                        else f"Open to departments: {', '.join(allowed_depts)}."
                    ),
                )
            )

    # 3. Graduation year check
    grad_years = criteria.get("graduation_years") or []
    student_year = education.get("graduation_year")
    if grad_years:
        year_label = ", ".join(str(y) for y in sorted(grad_years))
        if student_year is None:
            checks.append(
                RuleCheck(
                    rule="graduation_year",
                    passed=None,
                    required=year_label,
                    actual="Not provided",
                    reason="Add your graduation year to verify batch eligibility.",
                )
            )
        else:
            ok = int(student_year) in {int(y) for y in grad_years}
            checks.append(
                RuleCheck(
                    rule="graduation_year",
                    passed=ok,
                    required=year_label,
                    actual=str(student_year),
                    reason=(
                        f"Your graduation year ({student_year}) matches."
                        if ok
                        else f"Requires graduation batch: {year_label}."
                    ),
                )
            )

    # 4. CGPA check
    min_cgpa = criteria.get("min_cgpa")
    student_cgpa = education.get("cgpa")
    if min_cgpa is not None:
        if student_cgpa is None:
            checks.append(
                RuleCheck(
                    rule="min_cgpa",
                    passed=None,
                    required=f">= {min_cgpa}",
                    actual="Not provided",
                    reason=f"Add your CGPA to confirm you meet the {min_cgpa} minimum.",
                )
            )
        else:
            ok = float(student_cgpa) >= float(min_cgpa)
            checks.append(
                RuleCheck(
                    rule="min_cgpa",
                    passed=ok,
                    required=f">= {min_cgpa}",
                    actual=f"{student_cgpa}",
                    reason=(
                        f"Your CGPA ({student_cgpa}) meets the minimum ({min_cgpa})."
                        if ok
                        else f"CGPA {student_cgpa} is below the required minimum of {min_cgpa}."
                    ),
                )
            )

    # 5. Experience level check
    exp_levels = criteria.get("experience_levels") or []
    student_exp = str(profile.get("experience_level") or "Fresher").strip()
    if exp_levels:
        ok = student_exp.lower() in {lvl.strip().lower() for lvl in exp_levels}
        checks.append(
            RuleCheck(
                rule="experience_level",
                passed=ok,
                required=", ".join(exp_levels),
                actual=student_exp,
                reason=(
                    f"Experience level ({student_exp}) matches."
                    if ok
                    else f"Targets experience level: {', '.join(exp_levels)}."
                ),
            )
        )

    # 6. Skill gap analysis
    student_skills = _collect_student_skills(profile)
    req_skills = internship.get("required_skills") or []
    pref_skills = internship.get("preferred_skills") or []

    matched_req, missing_req = _diff_skills(student_skills, req_skills)
    matched_pref, missing_pref = _diff_skills(student_skills, pref_skills)

    total_req = len(matched_req) + len(missing_req)
    total_pref = len(matched_pref) + len(missing_pref)

    req_ratio = (len(matched_req) / total_req) if total_req > 0 else 1.0
    pref_ratio = (len(matched_pref) / total_pref) if total_pref > 0 else 1.0

    if total_req > 0 and total_pref > 0:
        skill_overlap = 0.8 * req_ratio + 0.2 * pref_ratio
    elif total_req > 0:
        skill_overlap = req_ratio
    elif total_pref > 0:
        skill_overlap = pref_ratio
    else:
        skill_overlap = 1.0

    # 7. Overall status and transparent eligibility score
    hard_failed = [c for c in checks if c.passed is False]
    hard_unknown = [c for c in checks if c.passed is None]
    hard_passed = [c for c in checks if c.passed is True]

    if hard_failed:
        status = "not_eligible"
        denom = len(checks) if checks else 1
        eligibility_score = 0.2 * (len(hard_passed) / denom)
        failed_names = ", ".join(c.rule for c in hard_failed)
        summary = f"Not eligible due to unmet criteria: {failed_names}."
    elif hard_unknown:
        status = "needs_review"
        eligibility_score = 0.45 + 0.25 * req_ratio
        unknown_names = ", ".join(c.rule for c in hard_unknown)
        summary = f"Needs review: missing profile info for {unknown_names}."
    elif missing_req:
        status = "partially_eligible"
        eligibility_score = 0.5 + 0.4 * req_ratio
        summary = (
            f"Meets all academic criteria, but missing {len(missing_req)} "
            f"required skill(s): {', '.join(missing_req)}."
        )
    else:
        status = "eligible"
        eligibility_score = 1.0
        summary = "Fully eligible: meets all stated criteria and required skills."

    return EligibilityResult(
        status=status,
        eligibility_score=round(eligibility_score, 4),
        skill_overlap_score=round(skill_overlap, 4),
        checks=checks,
        skill_gap=SkillGap(
            matched_required=matched_req,
            missing_required=missing_req,
            matched_preferred=matched_pref,
            missing_preferred=missing_pref,
            required_match_ratio=round(req_ratio, 4),
        ),
        summary=summary,
    )


def compute_final_score(
    semantic_score: float,
    skill_overlap_score: float,
    eligibility_score: float,
) -> float:
    """
    Transparent hybrid ranking formula:
    65% semantic similarity + 25% skill overlap + 10% eligibility score.
    """
    clamped_semantic = max(0.0, min(1.0, float(semantic_score)))
    score = (
        0.65 * clamped_semantic
        + 0.25 * float(skill_overlap_score)
        + 0.10 * float(eligibility_score)
    )
    return round(score, 4)
