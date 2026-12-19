# VoxHire AI — Multilingual AI-Powered Voice Interview Platform

A full-stack **React + Vite + Tailwind CSS + FastAPI + MongoDB** web application for conducting real-time multilingual voice interviews in **English**, **Tamil (தமிழ்)**, and **Hindi (हिन्दी)**.

## Core Architecture

```
UPLOADED RESUME (PDF/DOCX) + SELECTED JOB ROLE + SELECTED LANGUAGE
                │
                ▼
     Personalized AI Question Generator (LLM + Local NLP Fallback)
                │
                ▼
   Real-Time Voice Interview (Neural TTS + WAV Recording + Multilingual STT)
                │
                ▼
  Transparent 100-Point Rubric & Semantic Similarity Evaluation + PDF Report
```

## Project Folders

- `backend/` — FastAPI REST API, JWT authentication, MongoDB integration, NLP resume parser, personalized question generator, multilingual speech (TTS/STT), rubric evaluator, and ReportLab PDF export.
- `frontend/` — React.js + Vite + Tailwind CSS + Axios + React Router + Chart.js UI.

## Setup & Running Locally

### 1. Start MongoDB
Ensure your local MongoDB Windows service is running (or update `MONGODB_URI` in `backend/.env` with your **MongoDB Atlas** connection string).

### 2. Run the Backend (Terminal 1)
```powershell
cd "C:\Users\SHALINI S\.gemini\antigravity\scratch\Final year Multilingual AI powered voice interview\backend"
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Backend API docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Run the Frontend (Terminal 2)
```powershell
cd "C:\Users\SHALINI S\.gemini\antigravity\scratch\Final year Multilingual AI powered voice interview\frontend"
npm run dev
```
Open `http://localhost:5173` in Google Chrome or Microsoft Edge (recommended for microphone & Web Speech support).

### 4. Optional: Create an Admin Account
```powershell
cd "C:\Users\SHALINI S\.gemini\antigravity\scratch\Final year Multilingual AI powered voice interview\backend"
.\venv\Scripts\python.exe create_admin.py --email admin@example.com --password AdminPassword123
```

### 5. Optional: Enable Cloud LLM & Whisper Keys
Edit `backend/.env` (never put private keys in `frontend/`):
- `GEMINI_API_KEY=...` (or `GROQ_API_KEY=...` or `OPENAI_API_KEY=...`)
- If no external API key is provided, the app automatically runs using its built-in NLP resume analyzer, personalized multilingual question generator, `edge-tts` neural voices, and transparent rubric/semantic-similarity evaluator.

### 6. Run Backend Tests
```powershell
cd "C:\Users\SHALINI S\.gemini\antigravity\scratch\Final year Multilingual AI powered voice interview\backend"
.\venv\Scripts\python.exe -m pytest -v
```
