"""Interview result retrieval, history comparison, and downloadable PDF reports."""

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.database import get_database
from app.services.pdf_report import build_interview_pdf
from app.utils.security import get_current_user
from app.utils.serializers import serialize_value

router = APIRouter(prefix="/api/results", tags=["Results"])


@router.get("/history")
def get_results_history(current_user: dict = Depends(get_current_user)):
    db = get_database()
    results = list(
        db.results.find({"user_id": current_user["_id"]}).sort("created_at", -1)
    )
    interview_ids = [r["interview_id"] for r in results]
    interviews = {
        str(i["_id"]): i
        for i in db.interviews.find({"_id": {"$in": interview_ids}})
    }

    items = []
    for res in results:
        iid = str(res["interview_id"])
        interview = interviews.get(iid, {})
        items.append(
            {
                "interview_id": iid,
                "job_role": interview.get("job_role", ""),
                "language": interview.get("language", "English"),
                "interview_type": interview.get("interview_type", "Mixed"),
                "difficulty": interview.get("difficulty", "Intermediate"),
                "question_count": len(interview.get("questions", [])),
                "total_score": res.get("total_score", 0),
                "maximum_score": res.get("maximum_score", 0),
                "percentage": res.get("percentage", 0),
                "performance_level": res.get("performance_level", ""),
                "created_at": serialize_value(res.get("created_at")),
            }
        )
    return {"results": items}


def _load_owned_result(interview_id: str, current_user: dict) -> tuple[dict, dict, dict, list]:
    if not ObjectId.is_valid(interview_id):
        raise HTTPException(status_code=400, detail="Invalid interview ID.")

    db = get_database()
    iid = ObjectId(interview_id)
    interview = db.interviews.find_one({"_id": iid})
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to view this result.")

    result = db.results.find_one({"interview_id": iid})
    if not result:
        raise HTTPException(status_code=404, detail="Interview result not found. Complete the interview first.")

    answers = list(db.answers.find({"interview_id": iid}))
    owner = db.users.find_one({"_id": interview["user_id"]}) or current_user
    return result, interview, owner, answers


@router.get("/{interview_id}")
def get_interview_result(interview_id: str, current_user: dict = Depends(get_current_user)):
    result, interview, owner, answers = _load_owned_result(interview_id, current_user)
    ans_map = {a["question_id"]: a for a in answers}

    detailed_questions = []
    for q in interview.get("questions", []):
        ans = ans_map.get(q["id"], {})
        detailed_questions.append(
            {
                "question_id": q["id"],
                "order": q.get("order"),
                "category": q.get("category"),
                "target_skill": q.get("target_skill"),
                "question_text": q.get("question_text"),
                "answer_text": ans.get("answer_text", ""),
                "audio_reference": ans.get("audio_reference"),
                "score": ans.get("score", 0),
                "evaluation": ans.get("evaluation", {}),
            }
        )

    return {
        "result": {
            "interview_id": str(interview["_id"]),
            "candidate_name": owner.get("name", "Candidate"),
            "job_role": interview.get("job_role", ""),
            "language": interview.get("language", "English"),
            "interview_type": interview.get("interview_type", "Mixed"),
            "difficulty": interview.get("difficulty", "Intermediate"),
            "question_count": len(interview.get("questions", [])),
            "interview_date": serialize_value(interview.get("completed_at") or result.get("created_at")),
            "total_score": result.get("total_score", 0),
            "maximum_score": result.get("maximum_score", 0),
            "percentage": result.get("percentage", 0),
            "performance_level": result.get("performance_level", ""),
            "strengths": result.get("strengths", []),
            "weaknesses": result.get("weaknesses", []),
            "suggestions": result.get("suggestions", []),
            "recommended_topics": result.get("recommended_topics", []),
            "questions": detailed_questions,
        }
    }


@router.get("/{interview_id}/pdf")
def download_result_pdf(interview_id: str, current_user: dict = Depends(get_current_user)):
    result, interview, owner, answers = _load_owned_result(interview_id, current_user)
    pdf_bytes = build_interview_pdf(
        result_doc=result,
        interview_doc=interview,
        candidate_name=owner.get("name", "Candidate"),
        answers=answers,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="interview_report_{interview_id}.pdf"'
        },
    )
