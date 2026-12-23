from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

WorkMode = Literal["onsite", "hybrid", "remote"]


class EligibilityCriteria(BaseModel):
    allowed_degrees: List[str] = Field(default_factory=list)
    allowed_departments: List[str] = Field(default_factory=list)
    graduation_years: List[int] = Field(default_factory=list)
    min_cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    experience_levels: List[str] = Field(default_factory=list)


class InternshipCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    company: str = Field(min_length=1, max_length=160)
    location: str = Field(min_length=1, max_length=120)
    work_mode: WorkMode = "hybrid"
    domain: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=10, max_length=5000)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    eligibility: EligibilityCriteria = Field(default_factory=EligibilityCriteria)
    stipend: Optional[str] = None
    duration: Optional[str] = None
    apply_url: Optional[str] = None
    deadline: Optional[datetime] = None
    is_active: bool = True


class InternshipResponse(InternshipCreate):
    id: str
    semantic_text: str = ""
    semantic_hash: str = ""
    embedding_model: Optional[str] = None
    has_embedding: bool = False
    created_at: datetime
    updated_at: datetime


class InternshipListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: List[InternshipResponse]
