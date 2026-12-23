from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.search import EligibilityResult, EligibilityStatus, SearchFilters


class AgentAssistRequest(BaseModel):
    goal: str = Field(min_length=3, max_length=600)
    limit: int = Field(default=5, ge=1, le=15)
    only_eligible: bool = False
    auto_shortlist: bool = False
    use_llm: bool = True


class AgentTraceStep(BaseModel):
    step: int
    node: Literal["planner", "scout", "auditor", "coach", "action"]
    tool: Optional[str] = None
    input_summary: str
    output_summary: str
    decision: str


class AgentMatchCard(BaseModel):
    internship_id: str
    title: str
    company: str
    location: str
    work_mode: str
    domain: str
    apply_url: Optional[str] = None
    deadline: Optional[datetime] = None
    semantic_score: float
    final_score: float
    status: EligibilityStatus
    eligibility: EligibilityResult
    explanation: str
    strengths: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    action_plan: List[str] = Field(default_factory=list)


class PrepPlanItem(BaseModel):
    phase: str
    focus: str
    tasks: List[str] = Field(default_factory=list)


class ShortlistSuggestion(BaseModel):
    internship_id: str
    title: str
    company: str
    status: EligibilityStatus
    reason: str
    saved: bool = False


class AgentAssistResponse(BaseModel):
    run_id: str
    goal: str
    parsed_filters: SearchFilters
    search_attempts: int
    self_corrected: bool
    summary: str
    coach_mode: str
    eligible_matches: List[AgentMatchCard] = Field(default_factory=list)
    almost_eligible_matches: List[AgentMatchCard] = Field(default_factory=list)
    blocked_ineligible_count: int = 0
    missing_skills_priority: List[str] = Field(default_factory=list)
    prep_plan_14_days: List[PrepPlanItem] = Field(default_factory=list)
    shortlist_suggestions: List[ShortlistSuggestion] = Field(default_factory=list)
    trace: List[AgentTraceStep] = Field(default_factory=list)
    created_at: datetime


class AgentRunSummary(BaseModel):
    run_id: str
    goal: str
    search_attempts: int
    self_corrected: bool
    eligible_count: int
    almost_eligible_count: int
    blocked_ineligible_count: int
    coach_mode: str
    summary: str
    created_at: datetime


class AgentHistoryResponse(BaseModel):
    total: int
    items: List[AgentRunSummary] = Field(default_factory=list)
