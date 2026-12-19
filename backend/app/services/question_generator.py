"""Personalized AI Question Generation combining Resume + Job Role + Language."""

from typing import Dict, List
from app.services.ai_engine import call_llm_json
from app.services.language_config import get_language_meta, normalize_language

JOB_ROLES: Dict[str, dict] = {
    "Python Developer": {
        "core_skills": ["Python", "FastAPI", "Django", "Flask", "SQL", "REST API", "OOP", "Unit Testing"],
        "topics": ["Python data structures and decorators", "Async programming and FastAPI/Django", "Database indexing and ORM optimization"],
    },
    "Java Developer": {
        "core_skills": ["Java", "Spring Boot", "Microservices", "SQL", "OOP", "Multithreading", "REST API"],
        "topics": ["Java Collections and Streams", "Spring Boot dependency injection", "JVM memory management and concurrency"],
    },
    "Full Stack Developer": {
        "core_skills": ["React", "JavaScript", "TypeScript", "Node.js", "FastAPI", "MongoDB", "SQL", "REST API"],
        "topics": ["Frontend state management and React hooks", "REST API authentication and JWT", "Database schema design and deployment"],
    },
    "Frontend Developer": {
        "core_skills": ["React", "JavaScript", "TypeScript", "HTML", "CSS", "Tailwind CSS", "Performance"],
        "topics": ["React rendering lifecycle and hooks", "Responsive design and accessibility", "API integration and client caching"],
    },
    "Backend Developer": {
        "core_skills": ["Python", "Node.js", "FastAPI", "MongoDB", "PostgreSQL", "Docker", "REST API", "Redis"],
        "topics": ["API design and rate limiting", "Database query optimization", "Authentication, caching, and error handling"],
    },
    "AI/ML Engineer": {
        "core_skills": ["Python", "Machine Learning", "Deep Learning", "NLP", "PyTorch", "TensorFlow", "Scikit-learn", "LLM"],
        "topics": ["Model evaluation and overfitting prevention", "Feature engineering and NLP pipelines", "Deploying ML/LLM models into production APIs"],
    },
    "Data Analyst": {
        "core_skills": ["SQL", "Python", "Pandas", "Excel", "Power BI", "Tableau", "Statistics"],
        "topics": ["SQL joins, window functions, and aggregations", "Data cleaning and exploratory analysis", "KPI dashboards and stakeholder storytelling"],
    },
    "Data Scientist": {
        "core_skills": ["Python", "Machine Learning", "Statistics", "Pandas", "NumPy", "Scikit-learn", "SQL"],
        "topics": ["Hypothesis testing and A/B experiments", "Supervised vs unsupervised algorithms", "Bias-variance tradeoff and cross-validation"],
    },
    "Software Engineer": {
        "core_skills": ["Data Structures", "Algorithms", "System Design", "OOP", "Git", "SQL", "Testing"],
        "topics": ["Algorithmic complexity and data structures", "Object-oriented design principles", "Debugging, testing, and scalable architecture"],
    },
    "Web Developer": {
        "core_skills": ["HTML", "CSS", "JavaScript", "React", "Node.js", "MongoDB", "REST API"],
        "topics": ["Modern responsive layouts", "DOM, async fetch, and browser security (CORS/XSS)", "Full-stack form validation and persistence"],
    },
    "HR Interview": {
        "core_skills": ["Communication", "Teamwork", "Leadership", "Problem Solving", "Adaptability"],
        "topics": ["Career motivation and strengths", "Conflict resolution and teamwork", "Handling deadlines and learning from setbacks"],
    },
}


def get_job_roles_catalog() -> List[dict]:
    return [
        {"name": role, **meta}
        for role, meta in JOB_ROLES.items()
    ]


def _build_personalized_fallback_questions(
    resume: dict,
    job_role: str,
    custom_job_description: str,
    language: str,
    interview_type: str,
    difficulty: str,
    question_count: int,
) -> List[dict]:
    """Generate personalized, resume+role+language aware questions when LLM API is offline."""
    lang = normalize_language(language)
    skills = resume.get("skills") or ["Python", "Problem Solving"]
    projects = resume.get("projects") or []
    experience = resume.get("experience") or []
    education = resume.get("education") or []

    role_meta = JOB_ROLES.get(
        job_role,
        {
            "core_skills": skills[:5] or ["Software Engineering", "Problem Solving"],
            "topics": [
                custom_job_description[:120] if custom_job_description else f"Core concepts for {job_role}",
                "Architecture, debugging, and real-world trade-offs",
            ],
        },
    )

    role_skills_lower = {s.lower() for s in role_meta["core_skills"]}
    matched_skills = [s for s in skills if s.lower() in role_skills_lower]
    if not matched_skills:
        matched_skills = skills[:3] or role_meta["core_skills"][:3]

    primary_skill = matched_skills[0]
    secondary_skill = matched_skills[1] if len(matched_skills) > 1 else role_meta["core_skills"][0]
    project_snippet = projects[0][:110] if projects else f"your recent {primary_skill} project"
    exp_snippet = experience[0][:110] if experience else (education[0][:110] if education else f"your academic training in {job_role}")

    # Language-specific personalized templates grounded in the candidate's actual resume & role
    if lang == "Tamil":
        pool = [
            {
                "category": "Technical",
                "target_skill": primary_skill,
                "question_text": f"{job_role} பதவிக்கு விண்ணப்பித்துள்ளீர்கள். உங்கள் resume-ல் உள்ள {primary_skill} திறனை real-world problem தீர்க்க எப்படி பயன்படுத்தினீர்கள் என்பதை {difficulty} நிலையில் விளக்கவும்.",
                "expected_keywords": [primary_skill, "architecture", "performance", "implementation", "example"],
                "reference_answer": f"{primary_skill} பயன்படுத்தி practical problem தீர்த்த விதம், design choices, மற்றும் performance optimization பற்றி விளக்கம்.",
            },
            {
                "category": "Project",
                "target_skill": "Project Architecture",
                "question_text": f"உங்கள் resume-ல் குறிப்பிட்டுள்ள '{project_snippet}' project-ன் architecture, நீங்கள் சந்தித்த சவால்கள், மற்றும் {job_role} வேலைக்கு அது எப்படி பொருந்துகிறது என்பதைக் கூறவும்.",
                "expected_keywords": [primary_skill, secondary_skill, "challenge", "solution", "database", "api"],
                "reference_answer": f"Project-ன் architecture, data flow, சந்தித்த technical challenge மற்றும் அதை தீர்த்த வழிமுறை.",
            },
            {
                "category": "Technical",
                "target_skill": secondary_skill,
                "question_text": f"{job_role} role-ல் {secondary_skill} மற்றும் {primary_skill} ஆகியவற்றை இணைக்கும்போது error handling, scalability மற்றும் security-ஐ எவ்வாறு உறுதி செய்வீர்கள்?",
                "expected_keywords": [secondary_skill, "validation", "security", "scalability", "testing"],
                "reference_answer": f"{secondary_skill} உடன் input validation, authentication, error handling மற்றும் scalability practices.",
            },
            {
                "category": "Experience",
                "target_skill": "Experience & Learning",
                "question_text": f"உங்கள் '{exp_snippet}' அனுபவத்தில் நீங்கள் கற்றுக்கொண்ட மிக முக்கியமான technical அல்லது debugging பாடம் என்ன?",
                "expected_keywords": ["debug", "team", "testing", "solution", "improvement"],
                "reference_answer": "அனுபவத்தில் எதிர்கொண்ட சிக்கல், debugging approach, மற்றும் கற்றுக்கொண்ட best practices.",
            },
            {
                "category": "HR",
                "target_skill": "Role Fit",
                "question_text": f"நீங்கள் ஏன் {job_role} துறையைத் தேர்ந்தெடுத்தீர்கள்? உங்கள் {primary_skill} திறன் எங்கள் அணியில் எவ்வாறு மதிப்பைச் சேர்க்கும்?",
                "expected_keywords": [job_role, primary_skill, "team", "growth", "impact"],
                "reference_answer": f"{job_role} மீதான ஆர்வம், resume skills மூலம் team-க்கு தரும் பங்களிப்பு.",
            },
            {
                "category": "Technical",
                "target_skill": role_meta["core_skills"][-1],
                "question_text": f"{job_role} interview-வில் {role_meta['core_skills'][-1]} ஏன் முக்கியம்? உங்கள் code quality-ஐ மேம்படுத்த என்ன வழிமுறைகளைப் பின்பற்றுகிறீர்கள்?",
                "expected_keywords": [role_meta["core_skills"][-1], "testing", "clean code", "review", "maintainability"],
                "reference_answer": "Code quality, unit testing, modular design மற்றும் debugging practices.",
            },
            {
                "category": "Behavioral",
                "target_skill": "Problem Solving",
                "question_text": f"ஒரு project deadline நெருக்கடியில் புதிய technology கற்றுக்கொண்டு செயல்படுத்த வேண்டிய சூழ்நிலையை எப்படி சமாளித்தீர்கள்?",
                "expected_keywords": ["deadline", "plan", "priority", "learn", "result"],
                "reference_answer": "Situation, Task, Action, Result (STAR) முறையில் நேரம் மற்றும் சிக்கலை சமாளித்த விதம்.",
            },
        ]
    elif lang == "Hindi":
        pool = [
            {
                "category": "Technical",
                "target_skill": primary_skill,
                "question_text": f"आपने {job_role} भूमिका के लिए आवेदन किया है। आपके रिज्यूमे में {primary_skill} का उल्लेख है—कृपया {difficulty} स्तर पर बताएं कि आपने इसका उपयोग वास्तविक समस्या को हल करने के लिए कैसे किया?",
                "expected_keywords": [primary_skill, "implementation", "architecture", "performance", "example"],
                "reference_answer": f"{primary_skill} के उपयोग, architecture decisions और वास्तविक उदाहरण का स्पष्ट विवरण।",
            },
            {
                "category": "Project",
                "target_skill": "Project Architecture",
                "question_text": f"आपके रिज्यूमे के प्रोजेक्ट '{project_snippet}' की मुख्य तकनीकी संरचना (architecture), उसमें आई मुख्य चुनौती और {job_role} भूमिका से इसका संबंध समझाएं।",
                "expected_keywords": [primary_skill, secondary_skill, "challenge", "solution", "api", "database"],
                "reference_answer": "प्रोजेक्ट की संरचना, डेटा फ्लो, तकनीकी चुनौती और उसका समाधान।",
            },
            {
                "category": "Technical",
                "target_skill": secondary_skill,
                "question_text": f"{job_role} के रूप में {secondary_skill} और {primary_skill} के साथ काम करते समय आप सुरक्षा, error handling और scalability कैसे सुनिश्चित करेंगे?",
                "expected_keywords": [secondary_skill, "validation", "security", "scalability", "testing"],
                "reference_answer": "Input validation, error handling, authentication और scalable design patterns।",
            },
            {
                "category": "Experience",
                "target_skill": "Experience & Debugging",
                "question_text": f"आपके '{exp_snippet}' अनुभव से आपने सबसे महत्वपूर्ण तकनीकी या debugging सबक क्या सीखा और उसे अपने काम में कैसे लागू किया?",
                "expected_keywords": ["debug", "testing", "solution", "team", "improvement"],
                "reference_answer": "वास्तविक समस्या की पहचान, debugging प्रक्रिया और उससे मिला सुधार।",
            },
            {
                "category": "HR",
                "target_skill": "Role Fit",
                "question_text": f"आप {job_role} क्यों बनना चाहते हैं और आपके रिज्यूमे की {primary_skill} जैसी स्किल्स हमारी टीम की सफलता में कैसे मदद करेंगी?",
                "expected_keywords": [job_role, primary_skill, "team", "learning", "impact"],
                "reference_answer": f"{job_role} के प्रति उत्साह, मुख्य स्किल्स और टीम योगदान।",
            },
            {
                "category": "Technical",
                "target_skill": role_meta["core_skills"][-1],
                "question_text": f"{job_role} कार्य में {role_meta['core_skills'][-1]} की क्या भूमिका है? आप अपने कोड की गुणवत्ता और परीक्षण कैसे सुनिश्चित करते हैं?",
                "expected_keywords": [role_meta["core_skills"][-1], "testing", "clean code", "optimization"],
                "reference_answer": "Testing, code modularity, और performance optimization की तकनीकें।",
            },
            {
                "category": "Behavioral",
                "target_skill": "Teamwork & Deadline",
                "question_text": f"किसी प्रोजेक्ट की कठिन समय-सीमा (deadline) के दौरान आपने नई तकनीक सीखकर काम कैसे पूरा किया? उदाहरण सहित बताएं।",
                "expected_keywords": ["deadline", "priority", "learn", "collaboration", "result"],
                "reference_answer": "STAR पद्धति से स्थिति, कार्य, कदम और परिणाम का विवरण।",
            },
        ]
    else:
        pool = [
            {
                "category": "Technical",
                "target_skill": primary_skill,
                "question_text": f"Based on your resume, you have experience with {primary_skill}. For a {job_role} role at the {difficulty} level, explain a core design decision or optimization you applied using {primary_skill}.",
                "expected_keywords": [primary_skill, "design", "optimization", "performance", "example", "trade-off"],
                "reference_answer": f"Clear technical explanation of {primary_skill} fundamentals, design trade-offs, and a concrete optimization example relevant to {job_role}.",
            },
            {
                "category": "Project",
                "target_skill": "Project Architecture",
                "question_text": f"Walk me through your project '{project_snippet}'. How did you structure the architecture, handle edge cases, and choose between {primary_skill} and {secondary_skill}?",
                "expected_keywords": [primary_skill, secondary_skill, "architecture", "edge case", "database", "api"],
                "reference_answer": f"End-to-end explanation of '{project_snippet}' architecture, component choices, error handling, and measurable results.",
            },
            {
                "category": "Technical",
                "target_skill": secondary_skill,
                "question_text": f"As a {job_role}, how do you ensure security, input validation, and scalability when building features with {secondary_skill}?",
                "expected_keywords": [secondary_skill, "validation", "security", "authentication", "scalability", "testing"],
                "reference_answer": f"Practical strategies for validation, auth/access control, caching or indexing, and automated testing in {secondary_skill}.",
            },
            {
                "category": "Experience",
                "target_skill": "Experience & Debugging",
                "question_text": f"Reflecting on '{exp_snippet}', describe the hardest bug or technical bottleneck you resolved and how you verified the fix.",
                "expected_keywords": ["root cause", "debug", "logs", "testing", "fix", "metric"],
                "reference_answer": "Structured debugging workflow: reproducing the issue, root cause analysis, implementing a fix, and adding regression tests.",
            },
            {
                "category": "HR",
                "target_skill": "Role Alignment",
                "question_text": f"Why are you targeting the {job_role} position, and how do your resume strengths in {', '.join(matched_skills[:3])} align with this role?",
                "expected_keywords": [job_role, primary_skill, "strength", "team", "growth"],
                "reference_answer": f"Clear motivation for {job_role} backed by specific skills and measurable impact from past projects.",
            },
            {
                "category": "Technical",
                "target_skill": role_meta["core_skills"][-1],
                "question_text": f"In {job_role} workflows, how do you apply {role_meta['core_skills'][-1]} and automated testing to keep production reliable?",
                "expected_keywords": [role_meta["core_skills"][-1], "unit test", "integration", "ci/cd", "reliability"],
                "reference_answer": "Explanation of testing layers, code quality checks, and reliable deployment habits.",
            },
            {
                "category": "Behavioral",
                "target_skill": "Adaptability",
                "question_text": f"Tell me about a time you had to quickly learn an unfamiliar tool or resolve a disagreement in a team project.",
                "expected_keywords": ["situation", "action", "communication", "learn", "outcome"],
                "reference_answer": "STAR-structured behavioral story demonstrating communication, fast learning, and constructive outcome.",
            },
        ]

    # Add dynamic skill/topic questions if 10 or 15 questions are requested
    extra_skills = [s for s in (skills + role_meta["core_skills"]) if s not in {primary_skill, secondary_skill}]
    for idx, extra_skill in enumerate(extra_skills[:10]):
        if lang == "Tamil":
            pool.append(
                {
                    "category": "Technical" if interview_type != "HR" else "HR",
                    "target_skill": extra_skill,
                    "question_text": f"உங்கள் {job_role} தயாரிப்பில் {extra_skill} எவ்வாறு பயன்படுகிறது? ஒரு நடைமுறை உதாரணத்துடன் விளக்கவும்.",
                    "expected_keywords": [extra_skill, "example", "workflow", "benefit"],
                    "reference_answer": f"{extra_skill} பற்றிய நடைமுறை விளக்கம் மற்றும் {job_role} பயன்பாடு.",
                }
            )
        elif lang == "Hindi":
            pool.append(
                {
                    "category": "Technical" if interview_type != "HR" else "HR",
                    "target_skill": extra_skill,
                    "question_text": f"{job_role} के कार्य में {extra_skill} का उपयोग आप कैसे करते हैं? एक व्यावहारिक उदाहरण सहित समझाएं।",
                    "expected_keywords": [extra_skill, "example", "workflow", "solution"],
                    "reference_answer": f"{extra_skill} की अवधारणा और {job_role} में इसका व्यावहारिक उदाहरण।",
                }
            )
        else:
            pool.append(
                {
                    "category": "Technical" if interview_type != "HR" else "Behavioral",
                    "target_skill": extra_skill,
                    "question_text": f"How have you applied {extra_skill} in your work or projects, and what best practices matter most for a {job_role}?",
                    "expected_keywords": [extra_skill, "best practice", "example", "performance"],
                    "reference_answer": f"Practical explanation of {extra_skill} concepts, best practices, and real-world trade-offs for {job_role}.",
                }
            )

    # Filter or prioritize by interview_type
    if interview_type == "Technical":
        ordered = [q for q in pool if q["category"] in {"Technical", "Project", "Experience"}] + [
            q for q in pool if q["category"] not in {"Technical", "Project", "Experience"}
        ]
    elif interview_type == "HR":
        ordered = [q for q in pool if q["category"] in {"HR", "Behavioral", "Experience"}] + [
            q for q in pool if q["category"] not in {"HR", "Behavioral", "Experience"}
        ]
    elif interview_type == "Behavioral":
        ordered = [q for q in pool if q["category"] in {"Behavioral", "HR", "Project"}] + [
            q for q in pool if q["category"] not in {"Behavioral", "HR", "Project"}
        ]
    else:
        ordered = pool

    selected = []
    for idx in range(question_count):
        base = ordered[idx % len(ordered)]
        selected.append(
            {
                "id": f"q{idx + 1}",
                "order": idx + 1,
                "question_text": base["question_text"],
                "category": base["category"],
                "difficulty": difficulty,
                "target_skill": base["target_skill"],
                "expected_keywords": base["expected_keywords"],
                "reference_answer": base["reference_answer"],
            }
        )
    return selected


def generate_personalized_questions(
    resume: dict,
    job_role: str,
    custom_job_description: str,
    language: str,
    interview_type: str,
    difficulty: str,
    question_count: int,
) -> tuple[List[dict], str]:
    """
    Generate personalized interview questions using ALL THREE inputs:
    1. Candidate's uploaded resume
    2. Selected job role (+ custom job description)
    3. Preferred language (English, Tamil, Hindi)
    """
    lang_meta = get_language_meta(language)
    lang_name = lang_meta["name"]

    system_prompt = (
        f"You are an expert technical and HR interviewer conducting an interview strictly in {lang_name} "
        f"({lang_meta['native_name']}). Generate highly personalized questions grounded in the candidate's "
        f"actual resume skills, projects, and experience, tailored to the target job role. Return valid JSON only."
    )

    user_prompt = f"""Generate exactly {question_count} personalized interview questions in {lang_name}.

1. CANDIDATE RESUME:
- Candidate Name: {resume.get('candidate_name', 'Candidate')}
- Programming Languages: {', '.join(resume.get('programming_languages', [])) or 'None listed'}
- Technical Skills: {', '.join(resume.get('technical_skills', [])) or 'None listed'}
- Projects: {' | '.join(resume.get('projects', [])[:4]) or 'None listed'}
- Internships & Experience: {' | '.join(resume.get('experience', [])[:4]) or 'None listed'}
- Education: {' | '.join(resume.get('education', [])[:2]) or 'None listed'}
- Resume Summary: {resume.get('analysis', {}).get('summary', '')}

2. TARGET JOB ROLE:
- Role: {job_role}
- Custom Job Description: {custom_job_description or 'Standard industry expectations for this role'}

3. INTERVIEW SETTINGS:
- Language: {lang_name} (Write every question_text naturally in {lang_name}; keep standard technical terms clear)
- Interview Type: {interview_type}
- Difficulty: {difficulty}

Return JSON with this exact schema:
{{
  "questions": [
    {{
      "question_text": "string in {lang_name}",
      "category": "Technical | Project | Experience | HR | Behavioral",
      "target_skill": "string",
      "expected_keywords": ["keyword1", "keyword2", "keyword3", "keyword4"],
      "reference_answer": "concise ideal answer summary in {lang_name} or English"
    }}
  ]
}}"""

    llm_data, provider = call_llm_json(system_prompt, user_prompt, timeout=50.0)
    if isinstance(llm_data, dict) and isinstance(llm_data.get("questions"), list) and len(llm_data["questions"]) >= 1:
        questions = []
        for idx, item in enumerate(llm_data["questions"][:question_count]):
            q_text = str(item.get("question_text", "")).strip()
            if not q_text:
                continue
            questions.append(
                {
                    "id": f"q{len(questions) + 1}",
                    "order": len(questions) + 1,
                    "question_text": q_text,
                    "category": item.get("category", interview_type),
                    "difficulty": difficulty,
                    "target_skill": item.get("target_skill", job_role),
                    "expected_keywords": item.get("expected_keywords") or [job_role],
                    "reference_answer": item.get("reference_answer", ""),
                }
            )
        if len(questions) == question_count:
            return questions, provider

    fallback_questions = _build_personalized_fallback_questions(
        resume=resume,
        job_role=job_role,
        custom_job_description=custom_job_description,
        language=lang_name,
        interview_type=interview_type,
        difficulty=difficulty,
        question_count=question_count,
    )
    return fallback_questions, "local_nlp_fallback"
