from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class WorkerEvent:
    event_type: str
    case_id: str
    payload: dict[str, Any]
    occurred_at: datetime

    @classmethod
    def create(cls, event_type: str, case_id: str, payload: dict[str, Any] | None = None):
        return cls(event_type, case_id, payload or {}, datetime.now(timezone.utc))
