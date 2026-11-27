"""Document upload and HR review tests using a temp SQLite DB and temp upload folder."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database  # noqa: E402
import main  # noqa: E402
from document_rules import required_documents  # noqa: E402
from seed_users import seed_users  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Provide a TestClient with isolated temp SQLite DB and temp uploads folder."""
    temp_db = tmp_path / "test_documents_hr_onboarding.db"
    temp_uploads = tmp_path / "uploads"
    monkeypatch.setattr(database, "DB_PATH", temp_db)
    monkeypatch.setattr(main, "UPLOADS_DIR", temp_uploads)

    with TestClient(main.app) as test_client:
        seed_users()
        yield test_client


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": "test123"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_required_documents_rules() -> None:
    """Verify required_documents returns expected document sets for Fresher and Experienced."""
    assert required_documents("Fresher") == [
        "Aadhaar Card",
        "PAN Card",
        "Degree Certificate",
        "Bank Details",
    ]
    assert required_documents("Experienced") == [
        "Aadhaar Card",
        "PAN Card",
        "Degree Certificate",
        "Bank Details",
        "Relieving Letter",
        "Experience Certificate",
    ]


def test_employee_uploads_own_document_and_forbidden_for_other(
    client: TestClient,
) -> None:
    """Verify Employee can upload own doc and view file, but gets 403 for another employee."""
    hr_headers = _auth_headers(client, "hr@test.com")
    emp_headers = _auth_headers(client, "employee@test.com")

    create_other = client.post(
        "/api/employees",
        headers=hr_headers,
        json={
            "employee_name": "Priya Nair",
            "employee_id": "EMP-2002",
            "department": "Product",
            "job_role": "Product Manager",
            "joining_date": "2026-12-05",
            "employee_type": "Experienced",
        },
    )
    assert create_other.status_code == 201
    assert create_other.json()["required_documents_count"] == 6

    own_upload = client.post(
        "/api/employees/EMP-2001/documents",
        headers=emp_headers,
        data={"document_type": "PAN Card"},
        files={"file": ("pan.pdf", b"%PDF-1.4 fake pdf", "application/pdf")},
    )
    assert own_upload.status_code == 201
    doc = own_upload.json()
    assert doc["status"] == "Uploaded"
    assert doc["document_type"] == "PAN Card"

    file_resp = client.get(f"/api/documents/{doc['id']}/file", headers=emp_headers)
    assert file_resp.status_code == 200
    assert file_resp.content == b"%PDF-1.4 fake pdf"

    other_upload = client.post(
        "/api/employees/EMP-2002/documents",
        headers=emp_headers,
        data={"document_type": "PAN Card"},
        files={"file": ("pan.pdf", b"%PDF-1.4 fake pdf", "application/pdf")},
    )
    assert other_upload.status_code == 403
    assert (
        client.get("/api/employees/EMP-2002/documents", headers=emp_headers).status_code
        == 403
    )


def test_invalid_file_type_and_oversize_rejected(client: TestClient) -> None:
    """Verify unsupported extensions/MIME types and files > 5 MB are rejected."""
    emp_headers = _auth_headers(client, "employee@test.com")

    bad_type = client.post(
        "/api/employees/EMP-2001/documents",
        headers=emp_headers,
        data={"document_type": "Aadhaar Card"},
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert bad_type.status_code == 400

    oversize_bytes = b"a" * (5 * 1024 * 1024 + 1)
    too_large = client.post(
        "/api/employees/EMP-2001/documents",
        headers=emp_headers,
        data={"document_type": "Aadhaar Card"},
        files={"file": ("aadhaar.png", oversize_bytes, "image/png")},
    )
    assert too_large.status_code == 400


def test_hr_review_reupload_and_audit_entries(client: TestClient) -> None:
    """Verify reject requires comment (422), re-upload resets status, and audit logs exist."""
    hr_headers = _auth_headers(client, "hr@test.com")
    emp_headers = _auth_headers(client, "employee@test.com")

    upload_resp = client.post(
        "/api/employees/EMP-2001/documents",
        headers=emp_headers,
        data={"document_type": "Degree Certificate"},
        files={"file": ("degree.jpg", b"\xff\xd8\xff\xe0jpgdata", "image/jpeg")},
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["id"]

    # Reject without comment -> 422
    no_comment_reject = client.patch(
        f"/api/documents/{doc_id}/review",
        headers=hr_headers,
        json={"status": "Rejected", "comment": "   "},
    )
    assert no_comment_reject.status_code == 422

    # Reject with comment -> 200
    valid_reject = client.patch(
        f"/api/documents/{doc_id}/review",
        headers=hr_headers,
        json={"status": "Rejected", "comment": "Scan is blurry, please re-upload."},
    )
    assert valid_reject.status_code == 200
    rejected_doc = valid_reject.json()
    assert rejected_doc["status"] == "Rejected"
    assert rejected_doc["review_comment"] == "Scan is blurry, please re-upload."

    # Re-upload replaces previous row and resets status to Uploaded
    reupload = client.post(
        "/api/employees/EMP-2001/documents",
        headers=emp_headers,
        data={"document_type": "Degree Certificate"},
        files={"file": ("degree_clear.pdf", b"%PDF-1.4 clear", "application/pdf")},
    )
    assert reupload.status_code == 201
    reset_doc = reupload.json()
    assert reset_doc["id"] == doc_id
    assert reset_doc["status"] == "Uploaded"
    assert reset_doc["review_comment"] is None

    # HR approves the re-uploaded document
    approve_resp = client.patch(
        f"/api/documents/{doc_id}/review",
        headers=hr_headers,
        json={"status": "Approved"},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "Approved"

    # Verify DOCUMENT_UPLOADED and DOCUMENT_REVIEWED audit entries
    audit_resp = client.get("/api/audit?limit=50", headers=hr_headers)
    assert audit_resp.status_code == 200
    actions = [entry["action"] for entry in audit_resp.json()]
    assert "DOCUMENT_UPLOADED" in actions
    assert "DOCUMENT_REVIEWED" in actions
