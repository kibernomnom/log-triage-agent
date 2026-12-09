from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class AlertIn(BaseModel):
    source: str = Field(..., description="Originating system, e.g. zabbix, syslog")
    host: str
    message: str
    raw: dict | None = None


class Incident(BaseModel):
    id: int | None = None
    source: str
    host: str
    message: str
    severity: Severity
    probable_cause: str
    suggested_action: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RunbookDraft(BaseModel):
    incident_id: int
    markdown: str
