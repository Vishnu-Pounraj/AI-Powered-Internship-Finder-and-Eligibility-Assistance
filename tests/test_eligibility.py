from app.services.assistant import generate_grounded_explanation
from app.services.eligibility import compute_final_score, evaluate_eligibility


def _student(cgpa=7.8, year=2027, degree="B.Tech", dept="Computer Science", skills=None):
    return {
        "education": {
            "college_name": "XYZ College",
            "degree": degree,
            "department": dept,
            "graduation_year": year,
            "cgpa": cgpa,
        },
        "skills": skills if skills is not None else ["Python", "FastAPI", "SQL"],
        "projects": [
            {
                "title": "Internship API",
                "description": "REST API with FastAPI and MongoDB.",
                "technologies": ["FastAPI", "MongoDB"],
            }
        ],
        "experience_level": "Fresher",
    }


def _internship(**overrides):
    base = {
        "_id": "int-1",
        "title": "Backend Intern",
        "company": "Acme Corp",
        "required_skills": ["Python", "FastAPI", "SQL"],
        "preferred_skills": ["MongoDB", "Docker"],
        "eligibility": {
            "allowed_degrees": ["BTech", "B.E"],
            "allowed_departments": ["CSE", "IT"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.0,
            "experience_levels": ["Fresher"],
        },
    }
    base.update(overrides)
    return base


def test_fully_eligible_with_alias_normalization_and_project_tech():
    result = evaluate_eligibility(_student(), _internship())
    assert result.status == "eligible"
    assert result.eligibility_score == 1.0
    # MongoDB matched from project.technologies!
    assert "MongoDB" in result.skill_gap.matched_preferred
    assert result.skill_gap.missing_preferred == ["Docker"]


def test_partially_eligible_when_missing_required_skill():
    result = evaluate_eligibility(
        _student(skills=["Python", "FastAPI"]),
        _internship(),
    )
    assert result.status == "partially_eligible"
    assert result.skill_gap.missing_required == ["SQL"]
    assert 0.5 <= result.eligibility_score < 0.9


def test_not_eligible_when_cgpa_below_minimum():
    result = evaluate_eligibility(_student(cgpa=6.4), _internship())
    assert result.status == "not_eligible"
    cgpa_check = next(c for c in result.checks if c.rule == "min_cgpa")
    assert cgpa_check.passed is False


def test_needs_review_when_cgpa_missing():
    result = evaluate_eligibility(_student(cgpa=None), _internship())
    assert result.status == "needs_review"
    cgpa_check = next(c for c in result.checks if c.rule == "min_cgpa")
    assert cgpa_check.passed is None


def test_compute_final_score_blends_expected_weights():
    score = compute_final_score(semantic_score=0.8, skill_overlap_score=1.0, eligibility_score=1.0)
    assert score == 0.87


def test_grounded_explanation_mentions_strengths_and_gaps():
    profile = _student(skills=["Python", "FastAPI"])
    internship = _internship()
    elig = evaluate_eligibility(profile, internship)
    explained = generate_grounded_explanation(profile, internship, elig, semantic_score=0.82)
    assert explained.status == "partially_eligible"
    assert explained.generated_by == "grounded-template"
    assert any("SQL" in g for g in explained.gaps)
    assert any("Internship API" in s for s in explained.strengths)
    assert len(explained.action_plan) >= 1
