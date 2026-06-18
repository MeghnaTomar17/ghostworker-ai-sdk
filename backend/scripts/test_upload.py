"""Quick Phase 3 verification — run from backend: python scripts/test_upload.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from main import app

# Minimal valid PNG (1x1)
PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
    b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def main() -> None:
    client = TestClient(app)

    health = client.get("/api/v1/health")
    assert health.status_code == 200, health.text
    print("health:", health.json())

    response = client.post(
        "/api/v1/upload",
        data={"doc_type": "aadhaar"},
        files={"file": ("test_aadhaar.png", PNG_BYTES, "image/png")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    print("upload:", body)
    assert "workflow_id" in body
    assert "document_id" in body

    status = client.get(f"/api/v1/workflow/status/{body['workflow_id']}")
    assert status.status_code == 200, status.text
    status_body = status.json()
    print("status:", status_body)
    assert status_body["document_count"] == 1

    duplicate = client.post(
        "/api/v1/upload",
        data={"doc_type": "aadhaar", "workflow_id": body["workflow_id"]},
        files={"file": ("test_aadhaar.png", PNG_BYTES, "image/png")},
    )
    assert duplicate.status_code == 409, duplicate.text
    print("duplicate blocked:", duplicate.json())

    print("Phase 3 upload verification passed.")


if __name__ == "__main__":
    main()
