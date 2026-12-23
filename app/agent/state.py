from dataclasses import dataclass, field

from app.schemas.agent import (
    AgentMatchCard,
    AgentTraceStep,
    PrepPlanItem,
    ShortlistSuggestion,
)
from app.schemas.search import SearchFilters


@dataclass
class AgentState:
    """Shared state passed across Planner -> Scout -> Auditor -> Coach -> Action nodes."""

    run_id: str
    user_id: str
    goal: str
    limit: int
    only_eligible: bool
    auto_shortlist: bool
    use_llm: bool
    max_attempts: int = 3

    # Loaded context
    profile: dict = field(default_factory=dict)

    # Planner outputs
    current_query: str = ""
    initial_filters: SearchFilters = field(default_factory=SearchFilters)
    current_filters: SearchFilters = field(default_factory=SearchFilters)
    query_expanded_with_profile: bool = False

    # Scout outputs
    search_attempts: int = 0
    self_corrected: bool = False
    raw_candidates: list[tuple[dict, float]] = field(default_factory=list)
    seen_ids: set[str] = field(default_factory=set)

    # Auditor outputs
    eligible_matches: list[AgentMatchCard] = field(default_factory=list)
    almost_eligible_matches: list[AgentMatchCard] = field(default_factory=list)
    blocked_ineligible_count: int = 0

    # Coach outputs
    missing_skills_priority: list[str] = field(default_factory=list)
    prep_plan_14_days: list[PrepPlanItem] = field(default_factory=list)
    summary: str = ""
    coach_mode: str = "grounded-deterministic"

    # Action outputs (human-in-the-loop shortlist)
    shortlist_suggestions: list[ShortlistSuggestion] = field(default_factory=list)

    # Full observable reasoning/tool trace for demos & debugging
    trace: list[AgentTraceStep] = field(default_factory=list)

    def add_trace(
        self,
        *,
        node: str,
        tool: str | None,
        input_summary: str,
        output_summary: str,
        decision: str,
    ) -> None:
        self.trace.append(
            AgentTraceStep(
                step=len(self.trace) + 1,
                node=node,
                tool=tool,
                input_summary=input_summary,
                output_summary=output_summary,
                decision=decision,
            )
        )
