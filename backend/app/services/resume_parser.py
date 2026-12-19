"""Resume text extraction (PDF/DOCX) and NLP/AI resume analysis."""

from pathlib import Path
import re
from typing import Dict, List
from docx import Document
from pypdf import PdfReader

from app.services.ai_engine import call_llm_json

PROGRAMMING_LANGUAGES = [
    "Python", "Java", "JavaScript", "TypeScript", "C", "C++", "C#", "Go", "Rust",
    "PHP", "Ruby", "Swift", "Kotlin", "R", "SQL", "MATLAB", "Scala", "Dart",
]

TECHNICAL_SKILLS = [
    "React", "React.js", "Next.js", "Vue", "Angular", "Tailwind CSS", "HTML", "CSS",
    "Node.js", "Express", "FastAPI", "Django", "Flask", "Spring Boot",
    "MongoDB", "PostgreSQL", "MySQL", "Redis", "Firebase", "SQLite",
    "Machine Learning", "Deep Learning", "NLP", "Natural Language Processing",
    "Computer Vision", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy",
    "LangChain", "LLM", "OpenAI", "Transformers", "Hugging Face",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Git", "GitHub", "CI/CD",
    "REST API", "GraphQL", "Linux", "Power BI", "Tableau", "Excel",
    "Data Structures", "Algorithms", "System Design", "Microservices",
]

RECOMMENDED_CORE_SKILLS = [
    "Git", "REST API", "SQL", "Docker", "System Design",
    "Unit Testing", "Cloud Computing (AWS/GCP/Azure)", "Data Structures & Algorithms",
]


def extract_text_from_file(file_path: Path) -> str:
    """Extract raw text from a PDF or DOCX resume file."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    if suffix == ".docx":
        doc = Document(str(file_path))
        parts: List[str] = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts).strip()
    raise ValueError("Unsupported file format. Only PDF and DOCX are allowed.")


def _extract_section_lines(text: str, section_keywords: List[str], stop_keywords: List[str]) -> List[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    capturing = False
    collected: List[str] = []

    for line in lines:
        lower = line.lower().strip(":- ")
        is_heading = len(line) <= 60 and any(
            lower == kw or lower.startswith(f"{kw} ") or lower.startswith(f"{kw}:")
            for kw in section_keywords
        )
        is_stop = len(line) <= 60 and any(
            lower == kw or lower.startswith(f"{kw} ") or lower.startswith(f"{kw}:")
            for kw in stop_keywords
        )

        if is_heading:
            capturing = True
            continue
        if capturing and is_stop:
            break
        if capturing:
            cleaned = line.lstrip("•-*▪● ").strip()
            if cleaned:
                collected.append(cleaned)
        if len(collected) >= 12:
            break
    return collected


def _match_terms(text: str, catalog: List[str]) -> List[str]:
    found: List[str] = []
    for term in catalog:
        escaped = re.escape(term)
        # Word-boundary friendly check that also works for C++, C#, Node.js
        pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(term)
    return found


def _infer_candidate_name(text: str, fallback_name: str = "") -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:6]:
        if "@" in line or re.search(r"\d{5,}", line) or "resume" in line.lower():
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            return line
    return fallback_name or "Candidate"


def _local_nlp_analyze(text: str, fallback_name: str = "") -> Dict:
    all_stops = [
        "education", "academic", "skills", "technical skills", "projects",
        "experience", "internship", "internships", "work experience",
        "certifications", "certificates", "achievements", "summary", "objective",
    ]
    prog_langs = _match_terms(text, PROGRAMMING_LANGUAGES)
    tech_skills = _match_terms(text, TECHNICAL_SKILLS)
    combined_skills = list(dict.fromkeys(prog_langs + tech_skills))

    education = _extract_section_lines(
        text,
        ["education", "academic", "qualification", "qualifications"],
        [s for s in all_stops if s not in {"education", "academic"}],
    )
    if not education:
        education = [
            line.strip()
            for line in text.splitlines()
            if re.search(r"\b(B\.?Tech|B\.?E\.?|M\.?Tech|MCA|BCA|B\.?Sc|Bachelor|Master|University|College)\b", line, re.I)
        ][:5]

    projects = _extract_section_lines(
        text,
        ["projects", "academic projects", "personal projects", "key projects"],
        [s for s in all_stops if "project" not in s],
    )
    experience = _extract_section_lines(
        text,
        ["experience", "work experience", "internship", "internships"],
        [s for s in all_stops if "experience" not in s and "internship" not in s],
    )
    certifications = _extract_section_lines(
        text,
        ["certifications", "certificates", "licenses"],
        [s for s in all_stops if "certif" not in s],
    )

    candidate_name = _infer_candidate_name(text, fallback_name)

    strengths = []
    if prog_langs:
        strengths.append(f"Hands-on programming foundation in {', '.join(prog_langs[:5])}.")
    if tech_skills:
        strengths.append(f"Practical familiarity with {', '.join(tech_skills[:6])}.")
    if projects:
        strengths.append(f"Demonstrated project implementation ({len(projects)} project entries identified).")
    if experience:
        strengths.append("Includes real-world internship or industry experience.")
    if certifications:
        strengths.append(f"Verified learning through {len(certifications)} certification(s).")
    if not strengths:
        strengths.append("Resume structure uploaded and parsed successfully; add quantifiable technical details.")

    lower_skills = {s.lower() for s in combined_skills}
    missing_skills = [
        skill for skill in RECOMMENDED_CORE_SKILLS
        if skill.split("(")[0].strip().lower() not in lower_skills
    ][:5]

    summary = (
        f"{candidate_name} demonstrates capability across "
        f"{', '.join(combined_skills[:6]) if combined_skills else 'foundational software concepts'}"
        f"{f' with {len(projects)} listed project(s)' if projects else ''}"
        f"{' and practical internship/work experience' if experience else ''}."
    )

    return {
        "candidate_name": candidate_name,
        "programming_languages": prog_langs,
        "technical_skills": tech_skills,
        "skills": combined_skills,
        "education": education,
        "projects": projects,
        "experience": experience,
        "certifications": certifications,
        "analysis": {
            "extracted_skills": combined_skills,
            "strengths": strengths,
            "missing_skills": missing_skills,
            "summary": summary,
            "ai_provider": "local_nlp_fallback",
        },
    }


def analyze_resume_text(text: str, fallback_name: str = "") -> Dict:
    """Analyze extracted resume text via LLM if configured, else deterministic NLP."""
    local_result = _local_nlp_analyze(text, fallback_name=fallback_name)

    system_prompt = (
        "You are an expert technical recruiter and NLP resume analyzer. "
        "Extract structured details strictly from the provided resume text and return valid JSON only."
    )
    user_prompt = f"""Analyze this resume text and return JSON with exact keys:
{{
  "candidate_name": "string",
  "programming_languages": ["string"],
  "technical_skills": ["string"],
  "education": ["string"],
  "projects": ["string"],
  "experience": ["string"],
  "certifications": ["string"],
  "strengths": ["string"],
  "missing_skills": ["string"],
  "summary": "string"
}}

Resume Text:
\"\"\"
{text[:8000]}
\"\"\""""

    llm_data, provider = call_llm_json(system_prompt, user_prompt)
    if not isinstance(llm_data, dict):
        return local_result

    prog_langs = llm_data.get("programming_languages") or local_result["programming_languages"]
    tech_skills = llm_data.get("technical_skills") or local_result["technical_skills"]
    combined = list(dict.fromkeys([*prog_langs, *tech_skills]))

    return {
        "candidate_name": llm_data.get("candidate_name") or local_result["candidate_name"],
        "programming_languages": prog_langs,
        "technical_skills": tech_skills,
        "skills": combined,
        "education": llm_data.get("education") or local_result["education"],
        "projects": llm_data.get("projects") or local_result["projects"],
        "experience": llm_data.get("experience") or local_result["experience"],
        "certifications": llm_data.get("certifications") or local_result["certifications"],
        "analysis": {
            "extracted_skills": combined,
            "strengths": llm_data.get("strengths") or local_result["analysis"]["strengths"],
            "missing_skills": llm_data.get("missing_skills") or local_result["analysis"]["missing_skills"],
            "summary": llm_data.get("summary") or local_result["analysis"]["summary"],
            "ai_provider": provider,
        },
    }
