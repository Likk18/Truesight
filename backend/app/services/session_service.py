import asyncio
import logging
from sqlalchemy import select
from app.services.readiness_service import ReadinessService
from app.db.repositories import Repository
from app.db.models import Report
from app.domain.enums import SessionState
from app.errors import SessionCommandError, NotFoundError
from app.workers.coordinator import WorkerCoordinator, worker_coordinator
from app.workers.events import event_bus, EventEnvelope
from app.workers.protocol import WorkerContext
from app.workers.face_worker import FaceWorker

logger = logging.getLogger(__name__)


class SessionService:
    def __init__(self, repository: Repository, workers: list | None = None):
        self.repository = repository
        self.coordinator = WorkerCoordinator(workers if workers is not None else [FaceWorker()])

    def _run_async(self, coro):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            try:
                future = asyncio.run_coroutine_threadsafe(coro, loop)
                return future.result(timeout=10)
            except Exception:
                pass
        try:
            return asyncio.run(coro)
        except RuntimeError:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    future = asyncio.run_coroutine_threadsafe(coro, loop)
                    return future.result(timeout=10)
                else:
                    return loop.run_until_complete(coro)
            except Exception:
                pass

    def _coordinator_for_session(self, session_id: str) -> WorkerCoordinator:
        registered = worker_coordinator._session_workers.get(session_id)
        if registered:
            return WorkerCoordinator(list(registered.values()))
        return self.coordinator

    def _emit_timeline(self, session_id: str, event_type: str, description: str) -> None:
        try:
            env = EventEnvelope.create(
                "timeline_event",
                session_id,
                {"type": event_type, "description": description, "timestamp": EventEnvelope.create(event_type, session_id).timestamp},
            )
            self._run_async(event_bus.publish(env))
        except Exception:
            pass
    def create_session(self, case_id: str):
        return self.repository.create_session(case_id)

    def get_session(self, session_id: str):
        return self.repository.get_session(session_id)

    def get_active_session(self):
        return self.repository.get_active_session()

    def mark_ready(self, session_id: str):
        session = self.repository.get_session(session_id)
        if session.state != SessionState.PREPARING:
            raise SessionCommandError(f"Cannot mark ready from state {session.state}")
        return self.repository.update_session_state(session_id, SessionState.READY)

    def start_session(self, session_id: str):
        session = self.repository.get_session(session_id)
        if session.state not in (SessionState.PREPARING, SessionState.READY, SessionState.PAUSED):
            raise SessionCommandError(f"Cannot start session from state {session.state}")

        readiness = ReadinessService(self.repository).evaluate_case(session.case_id)
        if not readiness.can_start:
            raise SessionCommandError(
                "Session cannot be started because case readiness checks failed",
                details={"failed_checks": [item.model_dump() for item in readiness.failed]}
            )

        self.repository.update_session_state(session_id, SessionState.STARTING)
        self.repository.log_session_event(session_id, "SESSION_STARTING")

        context = WorkerContext(session_id=session.id, case_id=session.case_id)

        try:
            async def _run_start():
                await self.coordinator.start_all(context)

            self._run_async(_run_start())

            self.repository.update_session_state(session_id, SessionState.LIVE)
            self.repository.log_session_event(session_id, "SESSION_LIVE")
            self._emit_timeline(session_id, "START", "Assessment session started with live capture.")
            return self.repository.get_session(session_id)
        except Exception as e:
            self.repository.update_session_state(session_id, SessionState.FAILED)
            self.repository.log_session_event(session_id, "SESSION_FAILED", str(e))
            raise SessionCommandError(f"Failed to start session: {str(e)}")

    def pause_session(self, session_id: str, reason: str = "user"):
        session = self.repository.get_session(session_id)
        if session.state != SessionState.LIVE:
            raise SessionCommandError(f"Cannot pause session from state {session.state}")

        self.repository.update_session_state(session_id, SessionState.PAUSED)
        self.repository.log_session_event(session_id, "SESSION_PAUSED", reason)
        self._emit_timeline(session_id, "PAUSE", f"Session paused ({reason}).")

        coord = self._coordinator_for_session(session_id)
        try:
            async def _run_pause():
                await coord.pause_all()
            self._run_async(_run_pause())
        except Exception as e:
            logger.error(f"Error stopping workers during pause: {e}")

        return self.repository.get_session(session_id)

    def resume_session(self, session_id: str):
        session = self.repository.get_session(session_id)
        if session.state != SessionState.PAUSED:
            raise SessionCommandError(f"Cannot resume session from state {session.state}")

        readiness = ReadinessService(self.repository).evaluate_case(session.case_id)
        if not readiness.can_start:
            raise SessionCommandError(
                "Session cannot be resumed because case readiness checks failed",
                details={"failed_checks": [item.model_dump() for item in readiness.failed]}
            )

        self.repository.update_session_state(session_id, SessionState.STARTING)
        context = WorkerContext(session_id=session.id, case_id=session.case_id)

        coord = self._coordinator_for_session(session_id)
        try:
            async def _run_resume():
                await coord.resume_all(context)
            self._run_async(_run_resume())

            self.repository.update_session_state(session_id, SessionState.LIVE)
            self.repository.log_session_event(session_id, "SESSION_RESUMED")
            self._emit_timeline(session_id, "RESUME", "Assessment session resumed.")
            return self.repository.get_session(session_id)
        except Exception as e:
            self.repository.update_session_state(session_id, SessionState.FAILED)
            raise SessionCommandError(f"Failed to resume session: {str(e)}")

    def finalize_session(self, session_id: str):
        session = self.repository.get_session(session_id)
        if session.state == SessionState.COMPLETED:
            existing = self.repository.db.scalar(select(Report).where(Report.case_id == session.case_id))
            if existing:
                return existing
        from app.services.report_service import ReportService
        return ReportService(self.repository.db).finalize(session_id)

    def handle_disconnect(self, session_id: str):
        session = self.repository.get_session(session_id)
        if session.state == SessionState.LIVE:
            self.repository.update_session_state(session_id, SessionState.DISCONNECTED)
            coord = self._coordinator_for_session(session_id)
            try:
                async def _run_pause():
                    await coord.pause_all()
                self._run_async(_run_pause())
            except Exception:
                pass
            self.repository.update_session_state(session_id, SessionState.PAUSED)
            self.repository.log_session_event(session_id, "SESSION_DISCONNECTED")
            self._emit_timeline(session_id, "PAUSE", "Client disconnected; capture paused automatically.")
        return self.repository.get_session(session_id)
