import hashlib
import json
from pathlib import Path

BACKEND_DIR = Path(r"D:\Projects\TRUESIGHT\backend")
MANIFEST_PATH = BACKEND_DIR / "legacy" / "manifest.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not MANIFEST_PATH.exists():
        raise RuntimeError(f"Manifest not found: {MANIFEST_PATH}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for filename, info in manifest.items():
        target = BACKEND_DIR / info["path"]
        if not target.exists():
            raise RuntimeError(f"Missing runtime asset: {target}")
        actual_hash = sha256_file(target)
        if actual_hash != info["sha256"]:
            raise RuntimeError(f"Hash mismatch for {filename}: expected {info['sha256']}, got {actual_hash}")
    print("Runtime manifest check passed successfully.")


if __name__ == "__main__":
    main()
