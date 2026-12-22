from typing import Literal
from pydantic import BaseModel, Field


CheckStatus = Literal["READY", "UNAVAILABLE", "DENIED", "FAILED", "PENDING"]


class ReadinessCheckItem(BaseModel):
    key: str
    label: str
    status: CheckStatus
    message: str
    remediation: str | None = None


class ReadinessReport(BaseModel):
    case_id: str | None = None
    can_start: bool = False
    checks: dict[str, ReadinessCheckItem] = Field(default_factory=dict)
    failed: list[ReadinessCheckItem] = Field(default_factory=list)
