# Final-Year Project Demo & Viva Guide — VoxHire AI

## 1. Project Overview
**Title:** Multilingual AI-Powered Voice Interview Web Application  
**Core Formula:**  
`Uploaded Resume (PDF/DOCX) + Selected Job Role + Selected Language (English / Tamil / Hindi) = Personalized AI Voice Interview`

---

## 2. Technology Stack
- **Frontend:** React.js, Vite, Tailwind CSS, Axios, React Router, Chart.js
- **Backend:** Python, FastAPI, REST API, JWT Authentication (`PyJWT`), Password Hashing (`bcrypt`)
- **Database:** MongoDB / MongoDB Atlas (`pymongo`)
- **AI & Speech:**
  - **Resume NLP:** PDF (`pypdf`) & DOCX (`python-docx`) extraction + structured entity/skill/gap analysis
  - **Question Generation & Evaluation:** LLM JSON engine (Gemini / Groq / OpenAI) with built-in multilingual NLP & semantic-similarity fallback
  - **Text-to-Speech (TTS):** Neural voices (`edge-tts` — `en-IN-NeerjaNeural`, `ta-IN-PallaviNeural`, `hi-IN-SwaraNeural`) with browser `speechSynthesis` fallback
  - **Speech-to-Text (STT):** 16 kHz mono WAV recording + Groq/OpenAI Whisper / Google STT (`en-IN`, `ta-IN`, `hi-IN`) + Web Speech API live captioning + text fallback
  - **PDF Reports:** ReportLab (`GET /api/results/{interview_id}/pdf`)

---

## 3. MongoDB Database Design (5 Collections)
1. **`users`**: `name`, `email` (unique), `hashed_password`, `role` (`candidate` / `admin`), `is_active`, `preferred_language`, `bio`, `created_at`
2. **`resumes`**: `user_id` (ref `users`), `file_name`, `file_path`, `extracted_text`, `candidate_name`, `skills`, `programming_languages`, `technical_skills`, `education`, `projects`, `experience`, `certifications`, `analysis`, `created_at`
3. **`interviews`**: `user_id` (ref `users`), `resume_id` (ref `resumes`), `job_role`, `custom_job_description`, `language`, `interview_type`, `difficulty`, `question_count`, `duration_minutes`, `questions`, `status`, `current_question_index`, `created_at`
4. **`answers`**: `interview_id` (ref `interviews`), `user_id` (ref `users`), `question_id`, `answer_text`, `audio_reference`, `evaluation`, `score`, `submitted_at`
5. **`results`**: `interview_id` (ref `interviews`), `user_id` (ref `users`), `total_score`, `maximum_score`, `percentage`, `performance_level`, `strengths`, `weaknesses`, `suggestions`, `recommended_topics`, `created_at`

---

## 4. Transparent 100-Point Answer Evaluation Rubric
Each answer is scored out of **100** across 5 transparent dimensions:
- **Relevance to Question:** 0–20
- **Technical Correctness & Semantic Similarity:** 0–30 (Unicode-aware TF-IDF cosine + character n-gram similarity against expected reference outline)
- **Keyword Coverage:** 0–20 (supports mixed English technical terms inside Tamil/Hindi answers)
- **Completeness & Examples:** 0–15
- **Clarity of Explanation:** 0–15

**Final Percentage Formula:**
$$\text{Overall Score} = \left(\frac{\text{Total Marks Obtained}}{\text{Maximum Marks}}\right) \times 100$$

---

## 5. Live Demo Walkthrough Script (5 Minutes)
1. Open `http://localhost:5173` → show **Landing Page** and register a new candidate.
2. On **Dashboard**, show statistics cards and click **Upload Resume**.
3. Upload a PDF/DOCX resume → show **Resume Analysis** (extracted skills, projects, experience, strengths, missing skills).
4. Select **Job Role** (`AI/ML Engineer`), then select **Language** (`Tamil` or `Hindi` or `English`), configure **5 Questions / Intermediate**, and generate **Personalized Questions**.
5. Start the **Voice Interview** → demonstrate AI speaking in the chosen language, microphone recording (or text fallback), transcript review, instant per-question rubric score, and automatic completion.
6. Show the **Final Result Page** (overall %, Chart.js bar chart, strengths, improvement areas, **Download PDF Report**) and **Interview History**.
7. Log in as Admin (`admin@example.com` / `AdminPassword123`) → show **Admin Dashboard** analytics and user management.

---

## 6. Common Viva Questions & Answers
- **Q: How does your system personalize questions instead of asking generic ones?**  
  *A:* Every interview links `resume_id`, `job_role`, and `language`. The question generator extracts the candidate's matched skills, projects, and internship entries from MongoDB and injects them into the selected language prompt so each candidate gets questions about their own projects and stack.
- **Q: How do you handle Tamil and Hindi voice interviews?**  
  *A:* We use language-specific locales (`ta-IN`, `hi-IN`, `en-IN`) across neural TTS (`ta-IN-PallaviNeural`, `hi-IN-SwaraNeural`), 16 kHz mono WAV audio recording, Whisper/Google STT with explicit language codes, and Unicode-aware tokenization (`\u0B80-\u0BFF` for Tamil, `\u0900-\u097F` for Hindi) during evaluation.
- **Q: What happens if the microphone is denied or an external AI service is unavailable?**  
  *A:* The voice interview UI detects microphone denial and enables an editable text-answer fallback, while the backend automatically switches to its built-in NLP/rubric fallback engine so the interview never crashes.
