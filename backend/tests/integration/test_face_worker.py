import pytest
import asyncio
from unittest.mock import MagicMock, patch
from app.workers.face_worker import FaceWorker
from app.workers.protocol import WorkerContext


def test_face_worker_lifecycle():
    async def _run():
        context = WorkerContext(
            session_id="session-123",
            case_id="case-123",
            corpus_id="corpus-123",
            event_bus=MagicMock(),
            artifact_store=MagicMock(),
            settings=MagicMock(),
        )

        worker = FaceWorker()
        assert worker.name == "face"

        with patch("app.inference.face_adapter.FaceAdapter.start") as mock_start, \
             patch("app.inference.face_adapter.FaceAdapter.stop") as mock_stop:

            result = await worker.start(context)
            assert result.status == "READY"
            mock_start.assert_called_once_with("session-123")

            health = worker.health()
            assert health.status == "READY"

            await worker.pause()
            await worker.resume()

            await worker.stop()
            mock_stop.assert_called_once()

    asyncio.run(_run())
