from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class Education(BaseModel):
    college_name: str = Field(min_length=1, max_length=200)
    degree: str = Field(min_length=1, max_length=80)
    department: str = Field(min_length=1, max_length=120)
    graduation_year: int = Field(ge=2020, le=2035)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)


class Project(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=2000)
    technologies: List[str] = Field(default_factory=list)


class StudentProfileCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    phone: Optional[str] = None
    location: str = Field(min_length=1, max_length=120)
    education: Education
    skills: List[str] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    preferred_domains: List[str] = Field(default_factory=list)
    experience_level: str = "Fresher"


class StudentProfileResponse(StudentProfileCreate):
    user_id: str
    semantic_text: str = ""
    semantic_hash: str = ""
    embedding_model: Optional[str] = None
    has_embedding: bool = False
    updated_at: datetime
