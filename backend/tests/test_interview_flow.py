"""End-to-end backend tests for English, Tamil, Hindi interviews, rubric evaluation, PDF, speech, and admin."""

import io
import os
import struct
import uuid
import wave
from bson import ObjectId
from docx import Document
import pytest
from fastapi.testclient import TestClient

os.environ["MONGODB_DB_NAME"] = f"test_full_{uuid.uuid4().hex[:8]}"

from app.main import app  # noqa: E402
from app.database import ensure_indexes, get_database, get_mongo_client  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def test_db_lifecycle():
    ensure_indexes()
    yield
    get_mongo_client().drop_database(os.environ["MONGODB_DB_NAME"])


client = TestClient(app)


def _sample_resume_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("Shalini S")
    doc.add_paragraph("Education")
    doc.add_paragraph("B.Tech Computer Science, Anna University")
    doc.add_paragraph("Technical Skills")
    doc.add_paragraph("Python, Java, React, MongoDB, Machine Learning, FastAPI")
    doc.add_paragraph("Projects")
    doc.add_paragraph("Smart Fraud Detection Engine using Python, Machine Learning and MongoDB")
    doc.add_paragraph("Experience")
    doc.add_paragraph("AI/ML Engineer Intern at CloudLabs - Built FastAPI model inference APIs")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _create_wav_bytes(amplitude: int = 0, duration_sec: float = 1.0) -> bytes:
    buf = io.BytesIO()
    sample_rate = 16000
    n_frames = int(sample_rate * duration_sec)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = struct.pack(f"<{n_frames}h", *([amplitude] * n_frames))
        wf.writeframes(frames)
    return buf.getvalue()


@pytest.mark.parametrize(
    "language,expected_script_check,sample_good_answer",
    [
        (
            "English",
            lambda txt: any(c.isascii() and c.isalpha() for c in txt),
            (
                "In my Smart Fraud Detection Engine project using Python and Machine Learning, "
                "I designed a modular architecture with FastAPI REST APIs and MongoDB indexing. "
                "For example, we handled class imbalance, applied cross-validation, and added input validation "
                "and unit testing to optimize latency and reliability."
            ),
        ),
        (
            "Tamil",
            lambda txt: any("\u0B80" <= c <= "\u0BFF" for c in txt),
            (
                "எனது Smart Fraud Detection Engine project-ல் Python மற்றும் Machine Learning பயன்படுத்தி "
                "architecture வடிவமைத்தேன். உதாரணமாக FastAPI மற்றும் MongoDB database-ல் validation, "
                "performance optimization மற்றும் testing செயல்படுத்தினேன்."
            ),
        ),
        (
            "Hindi",
            lambda txt: any("\u0900" <= c <= "\u097F" for c in txt),
            (
                "मेरे Smart Fraud Detection Engine प्रोजेक्ट में मैंने Python और Machine Learning का उपयोग करके "
                "मॉड्यूलर architecture बनाया। उदाहरण के लिए FastAPI API और MongoDB में validation, "
                "security और performance optimization तथा testing लागू किया।"
            ),
        ),
    ],
)
def test_multilingual_interview_end_to_end(language, expected_script_check, sample_good_answer):
    email = f"cand_{language.lower()}@example.com"
    reg = client.post(
        "/api/auth/register",
        json={
            "name": f"Candidate {language}",
            "email": email,
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Upload resume
    up = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={
            "file": (
                "candidate.docx",
                _sample_resume_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up.status_code == 201
    resume_id = up.json()["resume"]["id"]

    # Create interview
    create_resp = client.post(
        "/api/interviews/create",
        headers=headers,
        json={
            "resume_id": resume_id,
            "job_role": "AI/ML Engineer",
            "language": language,
            "interview_type": "Mixed",
            "difficulty": "Intermediate",
            "question_count": 5,
            "duration_minutes": 15,
        },
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["interview"]["id"]

    # Generate personalized questions
    gen_resp = client.post(
        f"/api/interviews/{interview_id}/generate-questions",
        headers=headers,
    )
    assert gen_resp.status_code == 200
    questions = gen_resp.json()["interview"]["questions"]
    assert len(questions) == 5
    assert expected_script_check(questions[0]["question_text"])
    # Verify personalized content references resume skills or project
    combined_q = " ".join(q["question_text"] for q in questions)
    assert "Python" in combined_q or "Machine Learning" in combined_q or "Fraud Detection" in combined_q

    # Submit strong answer for Q1, weak answer for Q2, medium answers for Q3-Q5
    r1 = client.post(
        f"/api/interviews/{interview_id}/submit-answer",
        headers=headers,
        json={"question_id": questions[0]["id"], "answer_text": sample_good_answer},
    )
    assert r1.status_code == 200
    score1 = r1.json()["score"]

    r2 = client.post(
        f"/api/interviews/{interview_id}/submit-answer",
        headers=headers,
        json={"question_id": questions[1]["id"], "answer_text": "ok"},
    )
    assert r2.status_code == 200
    score2 = r2.json()["score"]
    assert score1 > score2  # Transparent rubric discriminates quality

    for q in questions[2:]:
        resp = client.post(
            f"/api/interviews/{interview_id}/submit-answer",
            headers=headers,
            json={"question_id": q["id"], "answer_text": sample_good_answer},
        )
        assert resp.status_code == 200

    # Complete interview & check percentage math
    comp = client.post(f"/api/interviews/{interview_id}/complete", headers=headers)
    assert comp.status_code == 200
    result = comp.json()["result"]
    expected_pct = round((result["total_score"] / 500) * 100, 2)
    assert result["maximum_score"] == 500
    assert result["percentage"] == expected_pct

    # Download PDF report
    pdf_resp = client.get(f"/api/results/{interview_id}/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # History endpoint includes completed interview
    hist = client.get("/api/interviews/history", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["summary"]["completed_interviews"] == 1


def test_speech_validation_and_admin_rbac():
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Regular User",
            "email": "rbac_user@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    # Silent WAV audio triggers warning cleanly
    silent_wav = _create_wav_bytes(amplitude=0, duration_sec=0.8)
    stt_silent = client.post(
        "/api/speech/transcribe",
        headers=headers,
        data={"language": "Tamil"},
        files={"audio": ("silent.wav", silent_wav, "audio/wav")},
    )
    assert stt_silent.status_code == 200
    assert stt_silent.json()["metrics"]["is_silent"] is True
    assert "warning" in stt_silent.json()

    # Invalid audio format rejected
    stt_bad = client.post(
        "/api/speech/transcribe",
        headers=headers,
        data={"language": "English"},
        files={"audio": ("bad.exe", b"1234567890" * 20, "application/octet-stream")},
    )
    assert stt_bad.status_code == 400

    # Candidate denied admin stats
    denied = client.get("/api/admin/stats", headers=headers)
    assert denied.status_code == 403

    # Promote user to admin in DB and verify access
    db = get_database()
    db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"role": "admin"}})

    stats = client.get("/api/admin/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_users"] >= 1

    users = client.get("/api/admin/users", headers=headers)
    assert users.status_code == 200
    assert len(users.json()["users"]) >= 1


def test_edge_cases_empty_answer_wrong_language_refresh_and_corrupt_resume():
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Edge Case Tester",
            "email": "edge_tester@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Corrupt PDF rejected cleanly with 400
    bad_pdf = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("corrupt.pdf", b"not a real pdf file content", "application/pdf")},
    )
    assert bad_pdf.status_code == 400

    # Upload valid resume
    up = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={
            "file": (
                "edge.docx",
                _sample_resume_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up.status_code == 201
    resume_id = up.json()["resume"]["id"]

    # Create English interview & generate questions
    iv = client.post(
        "/api/interviews/create",
        headers=headers,
        json={
            "resume_id": resume_id,
            "job_role": "Python Developer",
            "language": "English",
            "interview_type": "Technical",
            "difficulty": "Beginner",
            "question_count": 5,
            "duration_minutes": 15,
        },
    )
    interview_id = iv.json()["interview"]["id"]
    gen = client.post(f"/api/interviews/{interview_id}/generate-questions", headers=headers)
    questions = gen.json()["interview"]["questions"]

    # Whitespace-only answer rejected (422)
    empty_ans = client.post(
        f"/api/interviews/{interview_id}/submit-answer",
        headers=headers,
        json={"question_id": questions[0]["id"], "answer_text": "   "},
    )
    assert empty_ans.status_code == 422

    # Wrong-language answer (Tamil script in English interview) flags language_match=False
    wrong_lang = client.post(
        f"/api/interviews/{interview_id}/submit-answer",
        headers=headers,
        json={
            "question_id": questions[0]["id"],
            "answer_text": "பைதான் மற்றும் மெஷின் லெர்னிங் மிகவும் பயனுள்ளதாக உள்ளது உதாரணமாக API உருவாக்கினேன்.",
        },
    )
    assert wrong_lang.status_code == 200
    assert wrong_lang.json()["evaluation"]["language_match"] is False
    assert wrong_lang.json()["evaluation"]["detected_language"] == "Tamil"

    # Simulate page refresh mid-interview: GET /api/interviews/{id} restores index & saved answers
    refreshed = client.get(f"/api/interviews/{interview_id}", headers=headers)
    assert refreshed.status_code == 200
    iv_state = refreshed.json()["interview"]
    assert iv_state["status"] == "in_progress"
    assert iv_state["current_question_index"] == 1
    assert len(iv_state["answers"]) == 1

