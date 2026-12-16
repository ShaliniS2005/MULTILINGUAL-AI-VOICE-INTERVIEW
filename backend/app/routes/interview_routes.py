
import os
import json

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from bson import ObjectId

from google import genai
from google.genai import types

from app.config.database import get_database
from app.utils.security import decode_access_token


router = APIRouter(
    prefix="/api/interviews",
    tags=["Interview Management"]
)

security = HTTPBearer()

TOTAL_QUESTIONS = 20

SUPPORTED_LANGUAGES = [
    "English",
    "Tamil",
    "Hindi",
    "Malayalam",
    "Kannada",
    "Telugu"
]

SUPPORTED_INTERVIEW_TYPES = ["HR", "Technical"]


# Interview request structure
class InterviewCreate(BaseModel):
    resume_id: str
    interview_type: str
    language: str
    job_role: str = Field(min_length=2, max_length=100)


# Verify logged-in user
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    payload = decode_access_token(credentials.credentials)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return payload["sub"]


# Create interview session
@router.post("/create")
def create_interview(
    request: InterviewCreate,
    user_id: str = Depends(get_current_user)
):
    db = get_database()

    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    if not ObjectId.is_valid(request.resume_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid resume ID"
        )

    if request.interview_type not in SUPPORTED_INTERVIEW_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Interview type must be HR or Technical"
        )

    if request.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported interview language"
        )

    job_role = request.job_role.strip()

    if not job_role:
        raise HTTPException(
            status_code=400,
            detail="Please select a valid job role"
        )

    # Check resume ownership
    resume = db["resumes"].find_one({
        "_id": ObjectId(request.resume_id),
        "user_id": user_id
    })

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found for this user. Please upload your resume again."
        )

    # Create interview document
    interview_data = {
        "user_id": user_id,
        "resume_id": request.resume_id,
        "interview_type": request.interview_type,
        "job_role": job_role,
        "language": request.language,
        "question_count": TOTAL_QUESTIONS,
        "questions": [],
        "answers": [],
        "status": "created",
        "created_at": datetime.now(timezone.utc)
    }

    result = db["interviews"].insert_one(interview_data)

    return {
        "message": "Interview session created successfully",
        "interview_id": str(result.inserted_id),
        "resume_id": request.resume_id,
        "interview_type": request.interview_type,
        "job_role": job_role,
        "language": request.language,
        "question_count": TOTAL_QUESTIONS,
        "status": "created"
    }


# Generate exactly 20 AI interview questions
@router.post("/{interview_id}/generate-questions")
def generate_interview_questions(
    interview_id: str,
    user_id: str = Depends(get_current_user)
):
    db = get_database()

    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    if not ObjectId.is_valid(interview_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid interview ID"
        )

    # Find interview belonging to logged-in user
    interview = db["interviews"].find_one({
        "_id": ObjectId(interview_id),
        "user_id": user_id
    })

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview session not found"
        )

    # Find associated resume belonging to the same user
    resume = db["resumes"].find_one({
        "_id": ObjectId(interview["resume_id"]),
        "user_id": user_id
    })

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Associated resume not found"
        )

    resume_text = resume.get("extracted_text", "")

    if not isinstance(resume_text, str) or not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Resume contains no readable text"
        )

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key is not configured"
        )

    interview_type = interview["interview_type"]
    language = interview["language"]
    job_role = interview["job_role"]

    prompt = f"""
You are an experienced professional interviewer.

Create exactly 20 interview questions for the candidate.

JOB ROLE:
{job_role}

INTERVIEW TYPE:
{interview_type}

INTERVIEW LANGUAGE:
{language}

CANDIDATE RESUME:
{resume_text[:15000]}

IMPORTANT INSTRUCTIONS:

1. Generate exactly 20 unique questions.
2. All questions must be relevant to the selected job role.
3. Consider the candidate's actual resume, skills, projects,
   education and experience.
4. Do not invent qualifications or experience.
5. For a Technical interview, ask role-specific questions
   about concepts, tools, technologies, problem solving,
   projects and practical scenarios.
6. For an HR interview, ask about introduction, motivation,
   teamwork, communication, strengths, weaknesses,
   leadership, challenges and career goals.
7. Questions must be suitable for the selected role.
8. Avoid duplicate or repeated questions.
9. Use only the selected interview language for questions.
10. Mix easy, medium and challenging questions.
11. Questions should be clear and suitable for a real
    professional interview.
12. Do not include answers or explanations.

Return only valid JSON in this format:

{{
  "questions": [
    {{
      "question": "Question text",
      "category": "{interview_type}",
      "difficulty": "Easy"
    }}
  ]
}}

Return exactly 20 questions.
"""

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.4
            )
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response")

        result = json.loads(response.text)

        questions = result.get("questions", [])

        if not isinstance(questions, list):
            raise ValueError("Invalid questions format")

        if len(questions) != TOTAL_QUESTIONS:
            raise ValueError(
                "Gemini did not generate exactly 20 questions"
            )

        # Validate each question
        for question in questions:
            if not isinstance(question, dict):
                raise ValueError("Invalid question format")

            if not isinstance(question.get("question"), str):
                raise ValueError("Question text is missing")

            if not question["question"].strip():
                raise ValueError("Question text is empty")

            question.setdefault("category", interview_type)
            question.setdefault("difficulty", "Medium")

        # Save questions in MongoDB
        db["interviews"].update_one(
            {
                "_id": ObjectId(interview_id),
                "user_id": user_id
            },
            {
                "$set": {
                    "questions": questions,
                    "question_count": TOTAL_QUESTIONS,
                    "status": "questions_generated",
                    "questions_generated_at": datetime.now(timezone.utc)
                }
            }
        )

        return {
            "message": "20 AI interview questions generated successfully",
            "interview_id": interview_id,
            "interview_type": interview_type,
            "job_role": job_role,
            "language": language,
            "total_questions": len(questions),
            "questions": questions,
            "status": "questions_generated"
        }

    except HTTPException:
        raise

    except Exception as error:
        print("Gemini question generation error:", str(error))

        raise HTTPException(
            status_code=502,
            detail="Unable to generate 20 interview questions. Please try again."
        )
