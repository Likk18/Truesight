import asyncio
import logging
from typing import List
from app.workers.protocol import SessionWorker, WorkerContext
from app.errors import SessionCommandError

logger = logging.getLogger(__name__)


class GlobalWorkerCoordinator:
    def __init__(self):
        self._session_workers = {}  # session_id -> {worker_name: worker}

    def register_worker(self, session_id: str, worker: SessionWorker):
        if session_id not in self._session_workers:
            self._session_workers[session_id] = {}
        self._session_workers[session_id][worker.name] = worker

    def get_worker(self, session_id: str, worker_name: str) -> SessionWorker | None:
        return self._session_workers.get(session_id, {}).get(worker_name)

    def unregister_session(self, session_id: str):
        self._session_workers.pop(session_id, None)


worker_coordinator = GlobalWorkerCoordinator()


class WorkerCoordinator:
    def __init__(self, workers: List[SessionWorker] | None = None):
        self.workers = workers or []

    async def start_all(self, context: WorkerContext) -> None:
        started = []
        try:
            for worker in self.workers:
                logger.info(f"Starting worker: {worker.name}")
                await worker.start(context)
                worker_coordinator.register_worker(context.session_id, worker)
                started.append(worker)
        except Exception as e:
            logger.error(f"Worker start failed: {e}. Rolling back started workers.")
            for worker in reversed(started):
                try:
                    await worker.stop()
                except Exception as stop_err:
                    logger.error(f"Failed to stop worker {worker.name} during rollback: {stop_err}")
            raise SessionCommandError(f"Failed to start workers: {str(e)}")

    async def pause_all(self) -> None:
        for worker in self.workers:
            try:
                await worker.pause()
                await worker.stop()
            except Exception as e:
                logger.error(f"Error pausing worker {worker.name}: {e}")

    async def resume_all(self, context: WorkerContext) -> None:
        resumed = []
        try:
            for worker in self.workers:
                await worker.resume()
                worker_coordinator.register_worker(context.session_id, worker)
                resumed.append(worker)
        except Exception as e:
            logger.error(f"Worker resume failed: {e}. Rolling back.")
            for worker in reversed(resumed):
                try:
                    await worker.stop()
                except Exception:
                    pass
            raise SessionCommandError(f"Failed to resume workers: {str(e)}")

    async def stop_all(self) -> None:
        for worker in self.workers:
            try:
                await worker.stop()
            except Exception as e:
                logger.error(f"Error stopping worker {worker.name}: {e}")
