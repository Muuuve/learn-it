import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

# Covers, teacher photos, general uploads
ALLOWED_MIME_PREFIXES = (
    "image/",
    "application/pdf",
    "application/vnd",
    "application/msword",
    "application/octet-stream",
    "text/",
)

# Lesson documents: text files, PDF, Office presentations/docs (no video)
DOCUMENT_MIME_PREFIXES = (
    "application/pdf",
    "application/vnd",
    "application/msword",
    "application/rtf",
    "application/octet-stream",
    "text/",
)


def _media_root() -> Path:
    root = Path(get_settings().media_root)
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_upload(
    file: UploadFile,
    subdirectory: str,
    *,
    allowed_mime_prefixes: tuple[str, ...] | None = None,
) -> dict[str, str | int]:
    settings = get_settings()
    if file.size is not None and file.size > settings.max_upload_size_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")

    prefixes = allowed_mime_prefixes or ALLOWED_MIME_PREFIXES
    content_type = file.content_type or "application/octet-stream"
    if not any(content_type.startswith(prefix) or content_type == prefix for prefix in prefixes):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type")

    target_dir = _media_root() / subdirectory
    target_dir.mkdir(parents=True, exist_ok=True)

    original = file.filename or "file"
    suffix = Path(original).suffix
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    destination = target_dir / stored_name

    data = file.file.read()
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")

    destination.write_bytes(data)
    relative = f"{subdirectory}/{stored_name}".replace("\\", "/")
    return {
        "file_path": relative,
        "original_name": original,
        "mime_type": content_type,
        "size_bytes": len(data),
    }


def resolve_media_path(relative_path: str) -> Path:
    root = _media_root().resolve()
    full = (root / relative_path).resolve()
    if not str(full).startswith(str(root)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid path")
    if not full.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return full
