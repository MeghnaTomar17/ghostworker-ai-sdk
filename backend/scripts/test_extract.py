"""Phase 4 verification — upload + OCR extract. Run from backend: python scripts/test_extract.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from main import app

PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
    b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def main() -> None:
    with TestClient(app) as client:
        upload = client.post(
            "/api/v1/upload",
            data={"doc_type": "aadhaar"},
            files={"file": ("test_aadhaar.png", PNG_BYTES, "image/png")},
        )
        assert upload.status_code == 200, upload.text
        workflow_id = upload.json()["workflow_id"]
        print("upload:", upload.json())

        extract = client.post(f"/api/v1/extract/{workflow_id}")
        assert extract.status_code == 200, extract.text
        body = extract.json()
        print("extract:", body)
        assert body["documents_processed"] == 1
        assert body["documents_succeeded"] + body["documents_failed"] == 1

        summary = client.get(f"/api/v1/summary/{workflow_id}")
        assert summary.status_code == 200, summary.text
        summary_body = summary.json()
        print("summary extracted_fields:", summary_body["extracted_fields"])
        assert summary_body["documents"][0]["extraction_status"] in {"completed", "failed"}

    print("Phase 4 extract verification passed.")


if __name__ == "__main__":
    main()
