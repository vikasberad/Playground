from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EventModel(BaseModel):
    session_id: str
    t: float
    type: str
    metrics: Dict[str, Any]
    perception: Dict[str, Any]
    evidence: Dict[str, Any]
    rule_query: str


class KPIModel(BaseModel):
    session_id: str
    t: float
    kpis: Dict[str, float]


class SessionModel(BaseModel):
    session_id: str
    started_at: float
    ended_at: Optional[float] = None


class ReportRequest(BaseModel):
    session_id: str
    trainee_name: str = Field(default="Trainee")

