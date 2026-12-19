"""Resume upload, listing, NLP analysis retrieval, and deletion routes."""

from datetime import datetime, timezone
from pathlib import Path
import uuid
from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.database import get_database
from app.services.resume_parser import analyze_resume_text, extract_text_from_file
from app.utils.security import get_current_user
from app.utils.serializers import serialize_value

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def _serialize_resume(doc: dict, include_text: bool = False) -> dict:
    data = {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "file_name": doc.get("file_name", ""),
        "file_size": doc.get("file_size", 0),
        "candidate_name": doc.get("candidate_name", ""),
        "skills": doc.get("skills", []),
        "programming_languages": doc.get("programming_languages", []),
        "technical_skills": doc.get("technical_skills", []),
        "education": doc.get("education", []),
        "projects": doc.get("projects", []),
        "experience": doc.get("experience", []),
        "certifications": doc.get("certifications", []),
        "analysis": doc.get("analysis", {}),
        "created_at": serialize_value(doc.get("created_at")),
    }
    if include_text:
        data["extracted_text"] = doc.get("extracted_text", "")
    return data


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    settings = get_settings()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Please select a resume file to upload.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only PDF (.pdf) and Word (.docx) resumes are supported.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > settings.MAX_RESUME_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Resume file exceeds the {settings.MAX_RESUME_SIZE_BYTES // (1024 * 1024)} MB limit.",
        )

    safe_name = f"{current_user['_id']}_{uuid.uuid4().hex[:10]}{ext}"
    saved_path = settings.RESUME_UPLOAD_DIR / safe_name
    saved_path.write_bytes(content)

    try:
        extracted_text = extract_text_from_file(saved_path)
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"Could not read resume file. Please upload a valid PDF or DOCX. ({exc})",
        ) from exc

    if len(extracted_text.strip()) < 30:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Resume contains too little readable text (scanned images without text are not supported).",
        )

    parsed = analyze_resume_text(extracted_text, fallback_name=current_user.get("name", ""))

    resume_doc = {
        "user_id": current_user["_id"],
        "file_name": file.filename,
        "file_path": str(saved_path),
        "file_size": len(content),
        "extracted_text": extracted_text,
        "candidate_name": parsed["candidate_name"],
        "skills": parsed["skills"],
        "programming_languages": parsed["programming_languages"],
        "technical_skills": parsed["technical_skills"],
        "education": parsed["education"],
        "projects": parsed["projects"],
        "experience": parsed["experience"],
        "certifications": parsed["certifications"],
        "analysis": parsed["analysis"],
        "created_at": datetime.now(timezone.utc),
    }

    db = get_database()
    result = db.resumes.insert_one(resume_doc)
    resume_doc["_id"] = result.inserted_id

    return {
        "message": "Resume uploaded and analyzed successfully.",
        "resume": _serialize_resume(resume_doc),
    }


@router.get("")
def list_resumes(current_user: dict = Depends(get_current_user)):
    db = get_database()
    docs = list(
        db.resumes.find({"user_id": current_user["_id"]}).sort("created_at", -1)
    )
    return {"resumes": [_serialize_resume(doc) for doc in docs]}


@router.get("/{resume_id}/analysis")
def get_resume_analysis(resume_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID.")

    db = get_database()
    doc = db.resumes.find_one({"_id": ObjectId(resume_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if doc["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this resume.")

    return {"resume": _serialize_resume(doc, include_text=True)}


@router.delete("/{resume_id}")
def delete_resume(resume_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID.")

    db = get_database()
    doc = db.resumes.find_one({"_id": ObjectId(resume_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if doc["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this resume.")

    file_path = Path(doc.get("file_path", ""))
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    db.resumes.delete_one({"_id": doc["_id"]})
    return {"message": "Resume deleted successfully."}
