import asyncio
from fastapi import APIRouter, HTTPException, status, Request
from fastapi.responses import StreamingResponse
from app.workers.coordinator import worker_coordinator

router = APIRouter(prefix="/api/sessions", tags=["face-stream"])


async def mjpeg_generator(session_id: str, request: Request):
    last_frame_id = -1
    last_bytes: bytes | None = None
    while True:
        if await request.is_disconnected():
            break
        worker = worker_coordinator.get_worker(session_id, "face")
        if not worker or worker.health().status not in ["READY", "LIVE"]:
            await asyncio.sleep(0.15)
            continue

        pipeline = getattr(worker, "pipeline", None)
        current_id = getattr(pipeline, "_jpeg_frame_id", None) if pipeline is not None else None
        latest_jpeg = getattr(worker, "latest_jpeg", None)

        if latest_jpeg and (
            (current_id is not None and current_id != last_frame_id)
            or (current_id is None and latest_jpeg is not last_bytes)
        ):
            if current_id is not None:
                last_frame_id = current_id
            last_bytes = latest_jpeg
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                b"Content-Length: " + str(len(latest_jpeg)).encode() + b"\r\n\r\n"
                + latest_jpeg
                + b"\r\n"
            )
            await asyncio.sleep(0.066)  # ~15 fps cap to keep browser smooth
        else:
            await asyncio.sleep(0.05)


@router.get("/{session_id}/face/video-feed")
async def face_video_feed(session_id: str, request: Request):
    worker = worker_coordinator.get_worker(session_id, "face")
    if not worker or worker.health().status not in ["READY", "LIVE"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Face worker is not active for this session",
        )

    return StreamingResponse(
        mjpeg_generator(session_id, request),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )
