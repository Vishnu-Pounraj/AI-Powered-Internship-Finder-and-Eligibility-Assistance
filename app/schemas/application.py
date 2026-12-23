from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

ApplicationStatus = Literal[
    "shortlisted",
    "applied",
    "interviewing",
    "accepted",
    "rejected",
]


class ApplicationCreate(BaseModel):
    internship_id: str = Field(min_length=1)
    status: ApplicationStatus = "shortlisted"
    note: Optional[str] = Field(default=None, max_length=500)


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None
    note: Optional[str] = Field(default=None, max_length=500)


class ApplicationResponse(BaseModel):
    id: str
    user_id: str
    internship_id: str
    internship_title: str
    company: str
    location: str
    work_mode: str
    apply_url: Optional[str] = None
    deadline: Optional[datetime] = None
    status: ApplicationStatus
    note: Optional[str] = None
    source: str = "manual"
    created_at: datetime
    updated_at: datetime


class ApplicationListResponse(BaseModel):
    total: int
    items: List[ApplicationResponse] = Field(default_factory=list)
