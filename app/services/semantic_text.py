import hashlib
from typing import Iterable


def _clean_items(items: Iterable[str] | None) -> list[str]:
    """Strip whitespace and deduplicate case-insensitively while preserving order."""
    if not items:
        return []
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in items:
        if not isinstance(raw, str):
            continue
        value = " ".join(raw.split())
        if not value:
            continue
        key = value.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(value)
    return cleaned


def compute_semantic_hash(text: str) -> str:
    """Return a deterministic SHA-256 fingerprint for normalized semantic text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_profile_semantic_text(profile: dict) -> str:
    """
    Build canonical text representing a student's semantic fit.

    Intentionally excludes personal identifiers (name, phone) and hard numeric
    filters (CGPA, graduation year):
    - Editing phone/name will not trigger unnecessary re-embedding.
    - Hard rules belong in the deterministic eligibility engine.
    """
    education = profile.get("education") or {}
    degree = " ".join(str(education.get("degree") or "").split())
    department = " ".join(str(education.get("department") or "").split())
    experience_level = " ".join(str(profile.get("experience_level") or "Fresher").split())
    location = " ".join(str(profile.get("location") or "").split())

    skills = _clean_items(profile.get("skills"))
    domains = _clean_items(profile.get("preferred_domains"))
    certifications = _clean_items(profile.get("certifications"))

    project_lines: list[str] = []
    for proj in profile.get("projects") or []:
        if not isinstance(proj, dict):
            continue
        title = " ".join(str(proj.get("title") or "").split())
        desc = " ".join(str(proj.get("description") or "").split())
        techs = _clean_items(proj.get("technologies"))
        parts = [p for p in [title, desc] if p]
        if techs:
            parts.append(f"Technologies: {', '.join(techs)}")
        if parts:
            project_lines.append(" - ".join(parts))

    sections: list[str] = []
    edu_line = " ".join(p for p in [degree, department] if p)
    if edu_line:
        sections.append(f"Education: {edu_line}")
    if experience_level:
        sections.append(f"Experience Level: {experience_level}")
    if domains:
        sections.append(f"Preferred Domains: {', '.join(domains)}")
    if skills:
        sections.append(f"Skills: {', '.join(skills)}")
    if project_lines:
        sections.append(f"Projects: {' | '.join(project_lines)}")
    if certifications:
        sections.append(f"Certifications: {', '.join(certifications)}")
    if location:
        sections.append(f"Location: {location}")

    return "\n".join(sections)


def build_internship_semantic_text(internship: dict) -> str:
    """Build canonical text representing an internship's semantic content."""
    title = " ".join(str(internship.get("title") or "").split())
    domain = " ".join(str(internship.get("domain") or "").split())
    work_mode = " ".join(str(internship.get("work_mode") or "").split())
    location = " ".join(str(internship.get("location") or "").split())
    description = " ".join(str(internship.get("description") or "").split())

    required_skills = _clean_items(internship.get("required_skills"))
    preferred_skills = _clean_items(internship.get("preferred_skills"))

    sections: list[str] = []
    if title:
        sections.append(f"Role: {title}")
    if domain:
        sections.append(f"Domain: {domain}")
    if required_skills:
        sections.append(f"Required Skills: {', '.join(required_skills)}")
    if preferred_skills:
        sections.append(f"Preferred Skills: {', '.join(preferred_skills)}")
    if description:
        sections.append(f"Description: {description}")
    if location or work_mode:
        loc_bits = " ".join(p for p in [location, f"({work_mode})" if work_mode else ""] if p)
        sections.append(f"Location: {loc_bits}")

    return "\n".join(sections)


def build_profile_semantic_fields(profile: dict) -> tuple[str, str]:
    text = build_profile_semantic_text(profile)
    return text, compute_semantic_hash(text)


def build_internship_semantic_fields(internship: dict) -> tuple[str, str]:
    text = build_internship_semantic_text(internship)
    return text, compute_semantic_hash(text)
