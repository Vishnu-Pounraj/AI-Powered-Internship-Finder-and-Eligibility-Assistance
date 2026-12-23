from fastapi import APIRouter, Depends, Query

from app.agent.graph import run_internship_agent
from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.schemas.agent import (
    AgentAssistRequest,
    AgentAssistResponse,
    AgentHistoryResponse,
    AgentRunSummary,
)

router = APIRouter(
    prefix="/agent",
    tags=["Agentic AI Copilot"],
)


@router.post("/assist", response_model=AgentAssistResponse)
async def agent_assist(
    body: AgentAssistRequest,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Run the stateful Planner -> Scout (self-correcting) -> Auditor -> Coach -> Action
    copilot for a student's natural-language internship goal.
    """
    return await run_internship_agent(
        db=db,
        user_id=user["_id"],
        request=body,
    )


@router.get("/history", response_model=AgentHistoryResponse)
async def agent_history(
    limit: int = Query(default=10, ge=1, le=50),
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    query = {"user_id": user["_id"]}
    total = await db.agent_runs.count_documents(query)
    docs = (
        await db.agent_runs.find(query)
        .sort("created_at", -1)
        .limit(limit)
        .to_list(length=limit)
    )
    items = [
        AgentRunSummary(
            run_id=str(doc["_id"]),
            goal=doc["goal"],
            search_attempts=doc.get("search_attempts", 1),
            self_corrected=doc.get("self_corrected", False),
            eligible_count=doc.get("eligible_count", 0),
            almost_eligible_count=doc.get("almost_eligible_count", 0),
            blocked_ineligible_count=doc.get("blocked_ineligible_count", 0),
            coach_mode=doc.get("coach_mode", "grounded-deterministic"),
            summary=doc.get("summary", ""),
            created_at=doc["created_at"],
        )
        for doc in docs
    ]
    return AgentHistoryResponse(total=total, items=items)
