ALLOWED_MIME_TYPES: dict[str, str] = {
    "application/pdf": "pdf",
    "image/jpeg": "jpg",
    "image/png": "png",
}

ALLOWED_DOC_TYPES = frozenset({"aadhaar", "pan", "matric_certificate"})

WORKFLOW_STATUSES = frozenset({"pending", "processing", "completed", "failed"})
