
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from bson import ObjectId
from pathlib import Path
from pypdf import PdfReader
from docx import Document
from io import BytesIO

from app.config.database import get_database
from app.utils.security import decode_access_token

router = APIRouter(
    prefix="/api/resumes",
    tags=["Resume Upload"]
)

security = HTTPBearer()

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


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


def extract_pdf_text(file_bytes):
    reader = PdfReader(BytesIO(file_bytes))
    return "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def extract_docx_text(file_bytes):
    document = Document(BytesIO(file_bytes))
    return "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user)
):
    db = get_database()

    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    file_bytes = await file.read(MAX_FILE_SIZE + 1)

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must not exceed 5 MB"
        )

    try:
        if extension == ".pdf":
            extracted_text = extract_pdf_text(file_bytes)
        else:
            extracted_text = extract_docx_text(file_bytes)

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read this document"
        )

    if not extracted_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text found. Please upload a text-based resume."
        )

    resume_data = {
        "user_id": user_id,
        "filename": filename,
        "extracted_text": extracted_text,
        "file_type": extension,
        "extracted_characters": len(extracted_text)
    }

    result = db["resumes"].insert_one(resume_data)

    return {
        "message": "Resume uploaded successfully",
        "resume_id": str(result.inserted_id),
        "filename": filename,
        "extracted_characters": len(extracted_text)
    }


@router.get("/")
def get_my_resumes(
    user_id: str = Depends(get_current_user)
):
    db = get_database()

    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    resumes = db["resumes"].find(
        {"user_id": user_id},
        {
            "extracted_text": 0
        }
    )

    return [
        {
            "resume_id": str(resume["_id"]),
            "filename": resume.get("filename"),
            "file_type": resume.get("file_type"),
            "extracted_characters": resume.get(
                "extracted_characters", 0
            )
        }
        for resume in resumes
    ]
