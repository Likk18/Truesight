from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


@dataclass(frozen=True)
class WorkerEvent:
    event_type: str
    case_id: str
    payload: dict[str, Any]
    occurred_at: datetime

    @classmethod
    def create(cls, event_type: str, case_id: str, payload: dict[str, Any] | None = None):
        return cls(event_type, case_id, payload or {}, datetime.now(timezone.utc))


class EventEnvelope(BaseModel):
    version: int = 1
    type: str
    session_id: str
    timestamp: float = Field(default_factory=lambda: datetime.now(timezone.utc).timestamp())
    server_timestamp: float = Field(default_factory=lambda: datetime.now(timezone.utc).timestamp())
    payload: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def create(cls, type: str, session_id: str, payload: dict[str, Any] | None = None) -> EventEnvelope:
        now = datetime.now(timezone.utc).timestamp()
        return cls(
            version=1,
            type=type,
            session_id=session_id,
            timestamp=now,
            server_timestamp=now,
            payload=payload or {}
        )


class EventBus:
    def __init__(self, max_queue_size: int = 100):
        self._subscribers: Dict[str, List[asyncio.Queue[EventEnvelope]]] = {}
        self._loops: Dict[int, asyncio.AbstractEventLoop] = {}
        self._max_queue_size = max_queue_size

    async def subscribe(self, session_id: str) -> asyncio.Queue[EventEnvelope]:
        queue: asyncio.Queue[EventEnvelope] = asyncio.Queue(maxsize=self._max_queue_size)
        if session_id not in self._subscribers:
            self._subscribers[session_id] = []
        self._subscribers[session_id].append(queue)
        try:
            self._loops[id(queue)] = asyncio.get_running_loop()
        except RuntimeError:
            pass
        return queue

    def unsubscribe(self, session_id: str, queue: asyncio.Queue[EventEnvelope]) -> None:
        self._loops.pop(id(queue), None)
        if session_id in self._subscribers:
            if queue in self._subscribers[session_id]:
                self._subscribers[session_id].remove(queue)
            if not self._subscribers[session_id]:
                del self._subscribers[session_id]

    async def publish(self, event: EventEnvelope) -> None:
        session_id = event.session_id
        if session_id not in self._subscribers:
            return
        for queue in list(self._subscribers[session_id]):
            try:
                if queue.full():
                    if event.type in {"face_frame", "voice_signal_window"}:
                        continue
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                await queue.put(event)
            except Exception:
                pass

    def publish_threadsafe(self, event: EventEnvelope) -> None:
        session_id = event.session_id
        if session_id not in self._subscribers:
            return
        for queue in list(self._subscribers[session_id]):
            loop: Optional[asyncio.AbstractEventLoop] = self._loops.get(id(queue))
            if loop is None or loop.is_closed():
                continue

            def _put(q: asyncio.Queue[EventEnvelope] = queue, e: EventEnvelope = event) -> None:
                try:
                    if q.full():
                        if e.type in {"face_frame", "voice_signal_window"}:
                            return
                        try:
                            q.get_nowait()
                        except asyncio.QueueEmpty:
                            pass
                    q.put_nowait(e)
                except Exception:
                    pass

            try:
                loop.call_soon_threadsafe(_put)
            except Exception:
                pass


event_bus = EventBus()
