
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.database import (
    check_database_connection,
    create_database_indexes
)

from app.routes.auth_routes import router as auth_router
from app.routes.resume_routes import router as resume_router
from app.routes.resume_analysis_routes import (
    router as resume_analysis_router
)
from app.routes.interview_routes import router as interview_router


# Create FastAPI application
app = FastAPI(
    title="Multilingual AI Powered Voice Interview",
    description="AI-powered multilingual interview platform",
    version="1.0.0"
)


# CORS Configuration
frontend_url = os.getenv("FRONTEND_URL", "").rstrip("/")

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

if frontend_url:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Register API routers
app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(resume_analysis_router)
app.include_router(interview_router)


# Database Startup
@app.on_event("startup")
def startup_event():

    if check_database_connection():
        create_database_indexes()
        print("Database Connected Successfully!")
        print("Database indexes created successfully!")

    else:
        print("Warning: MongoDB is not connected!")


# Home Route
@app.get("/")
def home():

    return {
        "message": "Multilingual AI Interview API is running",
        "status": "Success"
    }


# Health Check Route
@app.get("/api/health")
def health_check():

    db_connected = check_database_connection()

    return {
        "status": "Running",
        "project": "Multilingual AI Powered Voice Interview",
        "database": (
            "Connected Successfully"
            if db_connected
            else "Not Connected"
        )
    }
