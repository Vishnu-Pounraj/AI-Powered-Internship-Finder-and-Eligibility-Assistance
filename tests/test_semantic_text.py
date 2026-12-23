from app.services.semantic_text import (
    build_internship_semantic_fields,
    build_profile_semantic_fields,
)


def _sample_profile(**overrides):
    base = {
        "full_name": "Maya Nair",
        "phone": "9999999999",
        "location": "Bengaluru",
        "education": {
            "college_name": "ABC Institute of Technology",
            "degree": "B.Tech",
            "department": "CSE",
            "graduation_year": 2027,
            "cgpa": 7.8,
        },
        "skills": ["Python", "FastAPI", "python", "MongoDB"],
        "projects": [
            {
                "title": "Movie API",
                "description": "Built a REST backend for movie ratings.",
                "technologies": ["FastAPI", "MongoDB"],
            }
        ],
        "certifications": ["AWS Cloud Practitioner"],
        "preferred_domains": ["Backend Development"],
        "experience_level": "Fresher",
    }
    base.update(overrides)
    return base


def test_phone_and_name_changes_preserve_semantic_hash():
    _, hash_a = build_profile_semantic_fields(_sample_profile())
    _, hash_b = build_profile_semantic_fields(
        _sample_profile(full_name="Maya K. Nair", phone="8888888888")
    )
    assert hash_a == hash_b


def test_cgpa_and_graduation_year_excluded_from_semantic_text():
    text, hash_a = build_profile_semantic_fields(_sample_profile())
    assert "7.8" not in text
    assert "2027" not in text

    updated = _sample_profile()
    updated["education"] = {**updated["education"], "cgpa": 9.1, "graduation_year": 2026}
    _, hash_b = build_profile_semantic_fields(updated)
    assert hash_a == hash_b


def test_skill_change_updates_semantic_hash_and_deduplicates():
    text_a, hash_a = build_profile_semantic_fields(_sample_profile())
    assert text_a.count("Python") == 1

    _, hash_b = build_profile_semantic_fields(
        _sample_profile(skills=["Python", "FastAPI", "MongoDB", "Docker"])
    )
    assert hash_a != hash_b


def test_internship_semantic_fields_deterministic():
    internship = {
        "title": "Backend Intern",
        "domain": "Backend Development",
        "work_mode": "remote",
        "location": "Bengaluru",
        "description": "Build APIs with Python.",
        "required_skills": ["Python", "SQL", "python"],
        "preferred_skills": ["Docker"],
    }
    text_1, hash_1 = build_internship_semantic_fields(internship)
    text_2, hash_2 = build_internship_semantic_fields(internship)
    assert text_1 == text_2
    assert hash_1 == hash_2
    assert "Required Skills: Python, SQL\n" in text_1
