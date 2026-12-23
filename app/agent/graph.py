from datetime import datetime, timezone
from uuid import uuid4

from app.agent.nodes import (
    _action_node,
    _auditor_node,
    _coach_node,
    _planner_node,
    _scout_node,
)
from app.agent.state import AgentState
from app.agent.tools import tool_get_profile
from app.core.config import settings
from app.schemas.agent import AgentAssistRequest, AgentAssistResponse


async def run_internship_agent(
    *,
    db,
    user_id: str,
    request: AgentAssistRequest,
) -> AgentAssistResponse:
    """
    Execute the full stateful agent workflow:
        Planner -> Scout (with self-correction loop) -> Auditor -> Coach -> Action
    and persist the run trace in `agent_runs`.
    """
    now = datetime.now(timezone.utc)
    state = AgentState(
        run_id=str(uuid4()),
        user_id=user_id,
        goal=request.goal.strip(),
        limit=request.limit,
        only_eligible=request.only_eligible,
        auto_shortlist=request.auto_shortlist,
        use_llm=request.use_llm,
        max_attempts=max(1, settings.AGENT_MAX_SEARCH_ATTEMPTS),
    )

    state.profile = await tool_get_profile(db, user_id)

    _planner_node(state)
    await _scout_node(state, db)
    _auditor_node(state)
    await _coach_node(state)
    await _action_node(state, db)

    response = AgentAssistResponse(
        run_id=state.run_id,
        goal=state.goal,
        parsed_filters=state.initial_filters,
        search_attempts=state.search_attempts,
        self_corrected=state.self_corrected,
        summary=state.summary,
        coach_mode=state.coach_mode,
        eligible_matches=state.eligible_matches,
        almost_eligible_matches=state.almost_eligible_matches,
        blocked_ineligible_count=state.blocked_ineligible_count,
        missing_skills_priority=state.missing_skills_priority,
        prep_plan_14_days=state.prep_plan_14_days,
        shortlist_suggestions=state.shortlist_suggestions,
        trace=state.trace,
        created_at=now,
    )

    await db.agent_runs.insert_one(
        {
            "_id": state.run_id,
            "user_id": user_id,
            "goal": state.goal,
            "search_attempts": state.search_attempts,
            "self_corrected": state.self_corrected,
            "eligible_count": len(state.eligible_matches),
            "almost_eligible_count": len(state.almost_eligible_matches),
            "blocked_ineligible_count": state.blocked_ineligible_count,
            "coach_mode": state.coach_mode,
            "summary": state.summary,
            "trace": [t.model_dump() for t in state.trace],
            "created_at": now,
        }
    )

    return response
