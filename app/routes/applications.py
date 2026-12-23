from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.agent.tools import tool_upsert_application
from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.schemas.application import (
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationStatus,
    ApplicationUpdate,
)

router = APIRouter(
    prefix="/applications",
    tags=["Application Tracker"],
)


def _serialize(doc: dict) -> ApplicationResponse:
    return ApplicationResponse(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        internship_id=doc["internship_id"],
        internship_title=doc["internship_title"],
        company=doc["company"],
        location=doc["location"],
        work_mode=doc.get("work_mode", "hybrid"),
        apply_url=doc.get("apply_url"),
        deadline=doc.get("deadline"),
        status=doc["status"],
        note=doc.get("note"),
        source=doc.get("source", "manual"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.get("", response_model=ApplicationListResponse)
async def list_applications(
    app_status: ApplicationStatus | None = Query(default=None, alias="status"),
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    query: dict = {"user_id": user["_id"]}
    if app_status:
        query["status"] = app_status
    docs = (
        await db.applications.find(query)
        .sort("updated_at", -1)
        .to_list(length=200)
    )
    return ApplicationListResponse(
        total=len(docs),
        items=[_serialize(d) for d in docs],
    )


@router.post(
    "",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def save_application(
    body: ApplicationCreate,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    internship = await db.internships.find_one({"_id": body.internship_id})
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found",
        )

    doc = await tool_upsert_application(
        db,
        user_id=user["_id"],
        internship=internship,
        app_status=body.status,
        note=body.note,
        source="manual",
    )
    return _serialize(doc)


@router.patch("/{internship_id}", response_model=ApplicationResponse)
async def update_application(
    internship_id: str,
    body: ApplicationUpdate,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    existing = await db.applications.find_one(
        {"user_id": user["_id"], "internship_id": internship_id}
    )
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tracked application not found",
        )

    updates: dict = {"updated_at": datetime.now(timezone.utc)}
    if body.status is not None:
        updates["status"] = body.status
    if body.note is not None:
        updates["note"] = body.note

    await db.applications.update_one({"_id": existing["_id"]}, {"$set": updates})
    updated = await db.applications.find_one({"_id": existing["_id"]})
    return _serialize(updated)


@router.delete("/{internship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(
    internship_id: str,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    result = await db.applications.delete_one(
        {"user_id": user["_id"], "internship_id": internship_id}
    )
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tracked application not found",
        )
