from typing import Protocol, Any
from pydantic import BaseModel


class WorkerContext(BaseModel):
    session_id: str
    case_id: str
    corpus_id: str | None = None
    settings: Any = None


class WorkerStartResult(BaseModel):
    status: str
    message: str | None = None


class WorkerHealth(BaseModel):
    status: str
    message: str | None = None


class SessionWorker(Protocol):
    name: str

    async def start(self, context: WorkerContext) -> WorkerStartResult:
        ...

    async def pause(self) -> None:
        ...

    async def resume(self) -> WorkerStartResult:
        ...

    async def stop(self) -> None:
        ...

    async def drain(self, timeout_seconds: float) -> None:
        ...

    def health(self) -> WorkerHealth | dict:
        ...
