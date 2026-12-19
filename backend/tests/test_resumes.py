"""Tests for Resume Upload (PDF/DOCX) and NLP Analysis."""

import io
import os
import uuid
import pytest
from docx import Document
from fastapi.testclient import TestClient

os.environ["MONGODB_DB_NAME"] = f"test_resume_{uuid.uuid4().hex[:8]}"

from app.main import app  # noqa: E402
from app.database import ensure_indexes, get_mongo_client  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def test_db_lifecycle():
    ensure_indexes()
    yield
    get_mongo_client().drop_database(os.environ["MONGODB_DB_NAME"])


client = TestClient(app)


def _create_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("Shalini S")
    doc.add_paragraph("Education")
    doc.add_paragraph("B.Tech Computer Science and Engineering, Anna University (2023-2027)")
    doc.add_paragraph("Technical Skills")
    doc.add_paragraph("Python, Java, React, FastAPI, MongoDB, Machine Learning, NLP")
    doc.add_paragraph("Projects")
    doc.add_paragraph("Multilingual AI Voice Interview System using React, FastAPI, MongoDB and LLM")
    doc.add_paragraph("Experience")
    doc.add_paragraph("AI/ML Intern at TechCorp - Built NLP classification pipelines")
    doc.add_paragraph("Certifications")
    doc.add_paragraph("MongoDB Developer Certification, Infosys Machine Learning Foundation")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_resume_upload_analysis_and_security():
    reg1 = client.post(
        "/api/auth/register",
        json={
            "name": "Shalini S",
            "email": "resume_user@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    token1 = reg1.json()["access_token"]

    # Invalid file extension rejected
    bad_ext = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {token1}"},
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Valid DOCX upload & NLP extraction
    docx_bytes = _create_sample_docx_bytes()
    up = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {token1}"},
        files={
            "file": (
                "Shalini_Resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up.status_code == 201
    resume = up.json()["resume"]
    assert "Python" in resume["programming_languages"]
    assert "React" in resume["technical_skills"]
    assert "MongoDB" in resume["technical_skills"]
    assert len(resume["projects"]) >= 1
    assert len(resume["experience"]) >= 1
    assert len(resume["certifications"]) >= 1
    assert resume["analysis"]["summary"]

    resume_id = resume["id"]

    # List resumes
    listed = client.get("/api/resumes", headers={"Authorization": f"Bearer {token1}"})
    assert listed.status_code == 200
    assert len(listed.json()["resumes"]) == 1

    # Fetch detailed analysis
    detail = client.get(
        f"/api/resumes/{resume_id}/analysis",
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert detail.status_code == 200
    assert "Multilingual AI Voice Interview" in detail.json()["resume"]["extracted_text"]

    # Second user cannot access first user's resume
    reg2 = client.post(
        "/api/auth/register",
        json={
            "name": "Other User",
            "email": "other@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    token2 = reg2.json()["access_token"]
    forbidden = client.get(
        f"/api/resumes/{resume_id}/analysis",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert forbidden.status_code == 403
