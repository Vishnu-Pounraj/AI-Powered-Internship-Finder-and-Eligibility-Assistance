from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.internship import InternshipResponse, WorkMode

EligibilityStatus = Literal[
    "eligible",
    "partially_eligible",
    "needs_review",
    "not_eligible",
]


class RuleCheck(BaseModel):
    rule: str
    passed: Optional[bool]
    required: str
    actual: str
    reason: str


class SkillGap(BaseModel):
    matched_required: List[str] = Field(default_factory=list)
    missing_required: List[str] = Field(default_factory=list)
    matched_preferred: List[str] = Field(default_factory=list)
    missing_preferred: List[str] = Field(default_factory=list)
    required_match_ratio: float = 1.0


class EligibilityResult(BaseModel):
    status: EligibilityStatus
    eligibility_score: float
    skill_overlap_score: float
    checks: List[RuleCheck] = Field(default_factory=list)
    skill_gap: SkillGap
    summary: str


class SearchFilters(BaseModel):
    location: Optional[str] = None
    work_mode: Optional[WorkMode] = None
    domain: Optional[str] = None
    only_eligible: bool = False
    active_only: bool = True


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=10, ge=1, le=50)
    filters: SearchFilters = Field(default_factory=SearchFilters)


class RecommendRequest(BaseModel):
    limit: int = Field(default=10, ge=1, le=50)
    filters: SearchFilters = Field(default_factory=SearchFilters)


class SearchMatchItem(BaseModel):
    internship: InternshipResponse
    semantic_score: float
    final_score: float
    eligibility: EligibilityResult


class SearchResponse(BaseModel):
    mode: Literal["query", "profile"]
    query: Optional[str] = None
    total_candidates: int
    results: List[SearchMatchItem] = Field(default_factory=list)


class EligibilityCheckResponse(BaseModel):
    internship_id: str
    title: str
    company: str
    eligibility: EligibilityResult


class EligibilityExplanationResponse(BaseModel):
    internship_id: str
    title: str
    company: str
    status: EligibilityStatus
    semantic_score: Optional[float] = None
    explanation: str
    strengths: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    action_plan: List[str] = Field(default_factory=list)
    generated_by: str = "grounded-template"
