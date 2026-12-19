"""Interview creation, AI question generation, answer submission, completion, and history."""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import get_database
from app.models.schemas import (
    CreateInterviewRequest,
    GenerateQuestionsRequest,
    SubmitAnswerRequest,
)
from app.services.evaluation_engine import compute_overall_summary, evaluate_answer
from app.services.language_config import get_language_meta, list_supported_languages, normalize_language
from app.services.question_generator import generate_personalized_questions, get_job_roles_catalog
from app.utils.security import get_current_user
from app.utils.serializers import serialize_value

router = APIRouter(prefix="/api/interviews", tags=["Interviews"])


def _serialize_interview(doc: dict, answers: list | None = None) -> dict:
    data = {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "resume_id": str(doc["resume_id"]),
        "job_role": doc.get("job_role", ""),
        "custom_job_description": doc.get("custom_job_description", ""),
        "language": doc.get("language", "English"),
        "language_meta": get_language_meta(doc.get("language", "English")),
        "interview_type": doc.get("interview_type", "Mixed"),
        "difficulty": doc.get("difficulty", "Intermediate"),
        "question_count": doc.get("question_count", 5),
        "duration_minutes": doc.get("duration_minutes", 15),
        "questions": doc.get("questions", []),
        "greeting_text": doc.get("greeting_text", ""),
        "closing_text": doc.get("closing_text", ""),
        "ai_provider": doc.get("ai_provider", ""),
        "status": doc.get("status", "configured"),
        "current_question_index": doc.get("current_question_index", 0),
        "created_at": serialize_value(doc.get("created_at")),
        "started_at": serialize_value(doc.get("started_at")),
        "completed_at": serialize_value(doc.get("completed_at")),
    }
    if answers is not None:
        data["answers"] = [
            {
                "id": str(a["_id"]),
                "question_id": a.get("question_id"),
                "answer_text": a.get("answer_text", ""),
                "audio_reference": a.get("audio_reference"),
                "evaluation": a.get("evaluation", {}),
                "score": a.get("score", 0),
                "submitted_at": serialize_value(a.get("submitted_at")),
            }
            for a in answers
        ]
    return data


def _get_owned_interview(interview_id: str, current_user: dict) -> dict:
    if not ObjectId.is_valid(interview_id):
        raise HTTPException(status_code=400, detail="Invalid interview ID.")
    db = get_database()
    doc = db.interviews.find_one({"_id": ObjectId(interview_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if doc["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this interview.")
    return doc


@router.get("/meta")
def get_interview_metadata():
    return {
        "languages": list_supported_languages(),
        "job_roles": get_job_roles_catalog(),
        "interview_types": ["Technical", "HR", "Behavioral", "Mixed"],
        "difficulties": ["Beginner", "Intermediate", "Advanced"],
        "question_counts": [5, 10, 15],
    }


@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_interview(
    payload: CreateInterviewRequest,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(payload.resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID.")

    db = get_database()
    resume = db.resumes.find_one({"_id": ObjectId(payload.resume_id)})
    if not resume:
        raise HTTPException(status_code=404, detail="Selected resume not found.")
    if resume["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="You do not own the selected resume.")

    try:
        canonical_lang = normalize_language(payload.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    lang_meta = get_language_meta(canonical_lang)
    candidate_name = resume.get("candidate_name") or current_user.get("name", "Candidate")

    interview_doc = {
        "user_id": current_user["_id"],
        "resume_id": resume["_id"],
        "job_role": payload.job_role.strip(),
        "custom_job_description": (payload.custom_job_description or "").strip(),
        "language": canonical_lang,
        "interview_type": payload.interview_type,
        "difficulty": payload.difficulty,
        "question_count": payload.question_count,
        "duration_minutes": payload.duration_minutes,
        "questions": [],
        "greeting_text": lang_meta["greeting_template"].format(
            name=candidate_name, role=payload.job_role.strip()
        ),
        "closing_text": lang_meta["closing_template"].format(name=candidate_name),
        "status": "configured",
        "current_question_index": 0,
        "created_at": datetime.now(timezone.utc),
    }

    res = db.interviews.insert_one(interview_doc)
    interview_doc["_id"] = res.inserted_id
    return {
        "message": "Interview configured successfully.",
        "interview": _serialize_interview(interview_doc),
    }


@router.post("/{interview_id}/generate-questions")
def generate_questions_for_interview(
    interview_id: str,
    payload: GenerateQuestionsRequest = GenerateQuestionsRequest(),
    current_user: dict = Depends(get_current_user),
):
    interview = _get_owned_interview(interview_id, current_user)
    if interview.get("questions") and not payload.regenerate:
        return {
            "message": "Questions already generated.",
            "interview": _serialize_interview(interview),
        }

    db = get_database()
    resume = db.resumes.find_one({"_id": interview["resume_id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Associated resume no longer exists.")

    questions, ai_provider = generate_personalized_questions(
        resume=resume,
        job_role=interview["job_role"],
        custom_job_description=interview.get("custom_job_description", ""),
        language=interview["language"],
        interview_type=interview["interview_type"],
        difficulty=interview["difficulty"],
        question_count=interview["question_count"],
    )

    now = datetime.now(timezone.utc)
    db.interviews.update_one(
        {"_id": interview["_id"]},
        {
            "$set": {
                "questions": questions,
                "ai_provider": ai_provider,
                "status": "ready" if interview.get("status") == "configured" else interview["status"],
                "questions_generated_at": now,
            }
        },
    )
    updated = db.interviews.find_one({"_id": interview["_id"]})
    return {
        "message": "Personalized interview questions generated successfully.",
        "interview": _serialize_interview(updated),
    }


@router.get("/history")
def get_interview_history(current_user: dict = Depends(get_current_user)):
    db = get_database()
    interviews = list(
        db.interviews.find({"user_id": current_user["_id"]}).sort("created_at", -1)
    )
    interview_ids = [i["_id"] for i in interviews]
    results = list(db.results.find({"interview_id": {"$in": interview_ids}}))
    result_map = {str(r["interview_id"]): r for r in results}

    history = []
    completed_percentages = []
    for item in interviews:
        iid = str(item["_id"])
        res = result_map.get(iid)
        pct = res.get("percentage") if res else None
        if pct is not None:
            completed_percentages.append(pct)
        history.append(
            {
                "id": iid,
                "job_role": item.get("job_role", ""),
                "language": item.get("language", "English"),
                "interview_type": item.get("interview_type", "Mixed"),
                "difficulty": item.get("difficulty", "Intermediate"),
                "question_count": len(item.get("questions", [])) or item.get("question_count", 5),
                "status": item.get("status", "configured"),
                "created_at": serialize_value(item.get("created_at")),
                "completed_at": serialize_value(item.get("completed_at")),
                "percentage": pct,
                "performance_level": res.get("performance_level") if res else None,
            }
        )

    total_completed = len(completed_percentages)
    avg_score = round(sum(completed_percentages) / total_completed, 2) if total_completed else 0.0
    best_score = max(completed_percentages) if completed_percentages else 0.0

    return {
        "summary": {
            "total_interviews": len(history),
            "completed_interviews": total_completed,
            "average_percentage": avg_score,
            "best_percentage": best_score,
        },
        "history": history,
    }


@router.get("/{interview_id}")
def get_interview(interview_id: str, current_user: dict = Depends(get_current_user)):
    interview = _get_owned_interview(interview_id, current_user)
    db = get_database()
    answers = list(db.answers.find({"interview_id": interview["_id"]}))
    return {"interview": _serialize_interview(interview, answers=answers)}


@router.post("/{interview_id}/submit-answer")
def submit_interview_answer(
    interview_id: str,
    payload: SubmitAnswerRequest,
    current_user: dict = Depends(get_current_user),
):
    interview = _get_owned_interview(interview_id, current_user)
    questions = interview.get("questions", [])
    if not questions:
        raise HTTPException(status_code=400, detail="Interview questions have not been generated yet.")

    q_index = next((idx for idx, q in enumerate(questions) if q["id"] == payload.question_id), None)
    if q_index is None:
        raise HTTPException(status_code=404, detail="Question ID not found in this interview.")

    question = questions[q_index]
    evaluation = evaluate_answer(
        question=question,
        answer_text=payload.answer_text,
        interview_language=interview["language"],
        job_role=interview["job_role"],
    )

    now = datetime.now(timezone.utc)
    db = get_database()
    answer_doc = {
        "interview_id": interview["_id"],
        "user_id": current_user["_id"],
        "question_id": payload.question_id,
        "answer_text": payload.answer_text.strip(),
        "audio_reference": payload.audio_reference,
        "time_spent_seconds": payload.time_spent_seconds or 0,
        "evaluation": evaluation,
        "score": evaluation["score"],
        "submitted_at": now,
    }

    db.answers.update_one(
        {"interview_id": interview["_id"], "question_id": payload.question_id},
        {"$set": answer_doc},
        upsert=True,
    )

    next_index = min(len(questions), q_index + 1)
    update_fields = {
        "status": "in_progress",
        "current_question_index": next_index,
    }
    if not interview.get("started_at"):
        update_fields["started_at"] = now

    db.interviews.update_one({"_id": interview["_id"]}, {"$set": update_fields})

    return {
        "message": "Answer evaluated and saved.",
        "question_id": payload.question_id,
        "score": evaluation["score"],
        "evaluation": evaluation,
        "next_question_index": next_index,
    }


@router.post("/{interview_id}/complete")
def complete_interview(
    interview_id: str,
    current_user: dict = Depends(get_current_user),
):
    interview = _get_owned_interview(interview_id, current_user)
    questions = interview.get("questions", [])
    if not questions:
        raise HTTPException(status_code=400, detail="Cannot complete an interview without generated questions.")

    db = get_database()
    answers = list(db.answers.find({"interview_id": interview["_id"]}))

    # Ensure unanswered questions are recorded with 0 marks so maximum_score is accurate
    answered_ids = {a["question_id"] for a in answers}
    now = datetime.now(timezone.utc)
    for q in questions:
        if q["id"] not in answered_ids:
            blank_eval = evaluate_answer(q, "", interview["language"], interview["job_role"])
            blank_doc = {
                "interview_id": interview["_id"],
                "user_id": current_user["_id"],
                "question_id": q["id"],
                "answer_text": "",
                "audio_reference": None,
                "evaluation": blank_eval,
                "score": 0,
                "submitted_at": now,
            }
            db.answers.update_one(
                {"interview_id": interview["_id"], "question_id": q["id"]},
                {"$set": blank_doc},
                upsert=True,
            )
            answers.append(blank_doc)

    summary = compute_overall_summary(
        answers=answers,
        questions=questions,
        job_role=interview["job_role"],
        interview_language=interview["language"],
    )

    result_doc = {
        "interview_id": interview["_id"],
        "user_id": current_user["_id"],
        "total_score": summary["total_score"],
        "maximum_score": summary["maximum_score"],
        "percentage": summary["percentage"],
        "performance_level": summary["performance_level"],
        "strengths": summary["strengths"],
        "weaknesses": summary["weaknesses"],
        "suggestions": summary["suggestions"],
        "recommended_topics": summary["recommended_topics"],
        "created_at": now,
    }

    db.results.update_one(
        {"interview_id": interview["_id"]},
        {"$set": result_doc},
        upsert=True,
    )
    db.interviews.update_one(
        {"_id": interview["_id"]},
        {"$set": {"status": "completed", "completed_at": now}},
    )

    return {
        "message": "Interview completed and evaluation report generated.",
        "interview_id": str(interview["_id"]),
        "result": serialize_value(result_doc),
    }
