from pathlib import Path
import hashlib
import os
import tempfile


def validate_pdf(content: bytes, mime_type: str, max_size: int | None = None) -> bool:
    if max_size is None:
        from app.config import settings
        max_size = settings.pdf_max_size_bytes
    if mime_type != "application/pdf" or not content.startswith(b"%PDF") or len(content) > max_size:
        raise ValueError("Invalid PDF document")
    return True


def write_atomic(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
