from __future__ import annotations

import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from app.db.engine import get_db
from app.db.repositories import Repository
from app.workers.events import event_bus, EventEnvelope
from app.services.session_service import SessionService

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/sessions/{session_id}")
async def websocket_session_endpoint(websocket: WebSocket, session_id: str, db: Session = Depends(get_db)):
    repo = Repository(db)
    try:
        session = repo.get_session(session_id)
    except Exception:
        await websocket.accept()
        await websocket.close(code=4004, reason="Session not found")
        return

    await websocket.accept()
    queue = await event_bus.subscribe(session_id)

    try:
        init_event = EventEnvelope.create("session_state", session_id, {
            "state": session.state,
            "session_id": session_id,
            "case_id": session.case_id,
        })
        await websocket.send_text(init_event.model_dump_json())

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=1.0)
                await websocket.send_text(event.model_dump_json())
            except asyncio.TimeoutError:
                pass

            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
            except asyncio.TimeoutError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        event_bus.unsubscribe(session_id, queue)
        try:
            service = SessionService(Repository(db))
            service.handle_disconnect(session_id)
        except Exception:
            pass
