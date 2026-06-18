from core.constants import ALLOWED_MIME_TYPES
from core.exceptions import AppError

_MAGIC_SIGNATURES: dict[str, list[bytes]] = {
    "application/pdf": [b"%PDF"],
    "image/jpeg": [b"\xff\xd8\xff"],
    "image/png": [b"\x89PNG\r\n\x1a\n"],
}


def validate_mime_type(content_type: str | None) -> str:
    if not content_type:
        raise AppError(
            "INVALID_FILE_TYPE",
            "Only PDF, JPEG, and PNG are allowed.",
            status_code=422,
        )
    mime = content_type.split(";")[0].strip().lower()
    if mime not in ALLOWED_MIME_TYPES:
        raise AppError(
            "INVALID_FILE_TYPE",
            "Only PDF, JPEG, and PNG are allowed.",
            status_code=422,
        )
    return mime


def validate_magic_bytes(data: bytes, mime: str) -> None:
    signatures = _MAGIC_SIGNATURES.get(mime, [])
    if not any(data.startswith(sig) for sig in signatures):
        raise AppError(
            "INVALID_FILE_CONTENT",
            "File content does not match the declared type.",
            status_code=422,
        )


def validate_file_size(size: int, max_bytes: int) -> None:
    if size <= 0:
        raise AppError("EMPTY_FILE", "Uploaded file is empty.", status_code=422)
    if size > max_bytes:
        raise AppError(
            "FILE_TOO_LARGE",
            f"File exceeds maximum size of {max_bytes // (1024 * 1024)}MB.",
            status_code=422,
        )
