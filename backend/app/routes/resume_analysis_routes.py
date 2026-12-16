
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from bson import ObjectId
import re

from app.config.database import get_database
from app.utils.security import decode_access_token


router = APIRouter(
    prefix="/api/resumes",
    tags=["Resume Analysis"]
)

security = HTTPBearer()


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


# Clean resume text
def clean_lines(text):
    return [
        re.sub(r"^[\s•●▪\-]+", "", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]


# Extract resume sections
def extract_section(lines, heading, next_headings):
    heading = heading.upper()

    try:
        start = next(
            i for i, line in enumerate(lines)
            if line.upper().strip() == heading
        )
    except StopIteration:
        return []

    result = []

    for line in lines[start + 1:]:
        if line.upper().strip() in next_headings:
            break

        result.append(line)

    return result


# Resume analysis API
@router.get("/{resume_id}/analyze")
def analyze_resume(
    resume_id: str,
    user_id: str = Depends(get_current_user)
):

    db = get_database()

    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    if not ObjectId.is_valid(resume_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid resume ID"
        )

    resume = db["resumes"].find_one({
        "_id": ObjectId(resume_id),
        "user_id": user_id
    })

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    resume_text = resume.get("extracted_text", "")

    if not isinstance(resume_text, str) or not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable resume text found"
        )

    lines = clean_lines(resume_text)

    candidate_name = lines[0] if lines else "Not identified"

    # Supported technical and professional skills
    skill_keywords = [
        "Python",
        "Java",
        "JavaScript",
        "React",
        "Node.js",
        "HTML",
        "CSS",
        "MongoDB",
        "MySQL",
        "SQL",
        "FastAPI",
        "Machine Learning",
        "Artificial Intelligence",
        "Microsoft Office",
        "Microsoft Excel",
        "Microsoft Word",
        "Data Entry",
        "Report Preparation",
        "Communication",
        "Leadership",
        "Teamwork",
        "Time Management",
        "Problem Solving"
    ]

    text_lower = resume_text.lower()

    # Detect complete skill words and phrases
    skills = []

    for skill in skill_keywords:
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(skill.lower())
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, text_lower):
            skills.append(skill)

    # Education details
    education = extract_section(
        lines,
        "EDUCATION",
        {
            "KEY SKILLS",
            "ADDITIONAL SKILLS",
            "PROFESSIONAL EXPERIENCE",
            "CONTACT",
            "PROFILE",
            "PROJECTS",
            "CERTIFICATIONS"
        }
    )

    # Professional experience
    experience = extract_section(
        lines,
        "PROFESSIONAL EXPERIENCE",
        {
            "EDUCATION",
            "KEY SKILLS",
            "ADDITIONAL SKILLS",
            "CONTACT",
            "PROFILE",
            "PROJECTS",
            "CERTIFICATIONS"
        }
    )

    return {
        "message": "Resume analysis completed successfully",
        "resume_id": resume_id,
        "candidate_name": candidate_name,
        "skills": skills,
        "education": education,
        "professional_experience": experience,
        "total_skills_found": len(skills),
        "extracted_characters": len(resume_text)
    }
