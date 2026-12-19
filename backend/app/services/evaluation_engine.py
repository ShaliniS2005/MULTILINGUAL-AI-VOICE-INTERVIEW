"""Transparent rubric-based & semantic-similarity AI answer evaluator."""

from collections import Counter
import math
import re
from typing import Dict, List
from langdetect import detect, LangDetectException

from app.services.ai_engine import call_llm_json
from app.services.language_config import normalize_language

# Supports English, Tamil (\u0B80-\u0BFF), and Devanagari/Hindi (\u0900-\u097F)
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_+#.]+|[\u0B80-\u0BFF]+|[\u0900-\u097F]+")

EXAMPLE_MARKERS = [
    "for example", "such as", "because", "therefore", "implemented", "built",
    "designed", "achieved", "reduced", "improved", "project", "internship",
    "உதாரணமாக", "ஏனெனில்", "பயன்படுத்தி", "உருவாக்கினேன்", "திட்டத்தில்",
    "उदाहरण", "क्योंकि", "इसलिए", "बनाया", "प्रोजेक्ट", "उपयोग",
]


def _tokenize(text: str) -> List[str]:
    return [tok.lower() for tok in TOKEN_PATTERN.findall(text or "") if len(tok) > 1]


def _char_ngrams(text: str, n: int = 3) -> Counter:
    cleaned = re.sub(r"\s+", " ", (text or "").lower().strip())
    if len(cleaned) < n:
        return Counter([cleaned]) if cleaned else Counter()
    return Counter(cleaned[i : i + n] for i in range(len(cleaned) - n + 1))


def _cosine_similarity(c1: Counter, c2: Counter) -> float:
    if not c1 or not c2:
        return 0.0
    common = set(c1.keys()) & set(c2.keys())
    dot = sum(c1[k] * c2[k] for k in common)
    mag1 = math.sqrt(sum(v * v for v in c1.values()))
    mag2 = math.sqrt(sum(v * v for v in c2.values()))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


def detect_text_language(text: str) -> str:
    """Detect script/language of candidate answer."""
    if not text or not text.strip():
        return "unknown"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "Tamil"
    if re.search(r"[\u0900-\u097F]", text):
        return "Hindi"
    try:
        code = detect(text)
        if code == "ta":
            return "Tamil"
        if code == "hi":
            return "Hindi"
        if code == "en":
            return "English"
        return code
    except LangDetectException:
        return "English"


def _feedback_strings(language: str, score: int, missing_kw: List[str], word_count: int) -> dict:
    if language == "Tamil":
        if word_count < 4:
            return {
                "feedback": "பதில் மிகவும் சுருக்கமாக உள்ளது. கருத்தை முழுமையாகவும் உதாரணங்களுடனும் விளக்கவும்.",
                "strengths": [],
                "improvements": ["குறைந்தது 3-5 வாக்கியங்களில் விரிவான பதில் அளிக்கவும்."],
            }
        strengths = ["கேள்விக்கு தொடர்புடைய முக்கிய கருத்துகளைக் குறிப்பிட்டுள்ளீர்கள்."] if score >= 60 else []
        improvements = []
        if missing_kw:
            improvements.append(f"இந்த முக்கிய technical சொற்களையும் சேர்க்கவும்: {', '.join(missing_kw[:3])}.")
        if word_count < 25:
            improvements.append("நடைமுறை project உதாரணம் சேர்த்து பதிலை விரிவுபடுத்தவும்.")
        return {
            "feedback": f"மதிப்பெண் {score}/100. " + (
                "நல்ல தொழில்நுட்பத் தெளிவு." if score >= 75 else "கூடுதல் விவரம் மற்றும் உதாரணங்கள் மூலம் பதிலை மேம்படுத்தலாம்."
            ),
            "strengths": strengths,
            "improvements": improvements or ["தொடர்ந்து தெளிவான உதாரணங்களுடன் பதிலளிக்கவும்."],
        }

    if language == "Hindi":
        if word_count < 4:
            return {
                "feedback": "उत्तर बहुत संक्षिप्त है। कृपया विषय को उदाहरण के साथ विस्तार से समझाएं।",
                "strengths": [],
                "improvements": ["कम से कम 3-5 वाक्यों में पूरा उत्तर दें।"],
            }
        strengths = ["उत्तर प्रश्न के विषय से संबंधित और स्पष्ट है।"] if score >= 60 else []
        improvements = []
        if missing_kw:
            improvements.append(f"इन मुख्य तकनीकी शब्दों को शामिल करें: {', '.join(missing_kw[:3])}।")
        if word_count < 25:
            improvements.append("अपने प्रोजेक्ट से एक व्यावहारिक उदाहरण जोड़ें।")
        return {
            "feedback": f"स्कोर {score}/100। " + (
                "अच्छी तकनीकी समझ।" if score >= 75 else "अधिक तकनीकी विवरण और उदाहरण जोड़कर उत्तर बेहतर बनाया जा सकता है।"
            ),
            "strengths": strengths,
            "improvements": improvements or ["स्पष्ट संरचना और उदाहरणों के साथ उत्तर देना जारी रखें।"],
        }

    if word_count < 4:
        return {
            "feedback": "Answer is too brief to demonstrate understanding. Please provide a full explanation with examples.",
            "strengths": [],
            "improvements": ["Elaborate with core concepts and a practical example (at least 3-5 sentences)."],
        }
    strengths = ["Relevant response addressing the core question."] if score >= 60 else []
    improvements = []
    if missing_kw:
        improvements.append(f"Include key concepts such as: {', '.join(missing_kw[:3])}.")
    if word_count < 25:
        improvements.append("Expand with a concrete project example and measurable outcome.")
    return {
        "feedback": f"Scored {score}/100. " + (
            "Strong technical clarity and relevance." if score >= 75 else "Adding deeper technical reasoning and examples will raise your score."
        ),
        "strengths": strengths,
        "improvements": improvements or ["Maintain structured explanations with trade-offs."],
    }


def evaluate_answer(
    question: dict,
    answer_text: str,
    interview_language: str,
    job_role: str,
) -> dict:
    """
    Transparent 100-point rubric evaluation:
    - relevance (0-20)
    - technical_semantic_similarity (0-30)
    - keyword_coverage (0-20)
    - completeness (0-15)
    - clarity (0-15)
    """
    lang = normalize_language(interview_language)
    cleaned_answer = (answer_text or "").strip()
    words = _tokenize(cleaned_answer)
    word_count = len(words)

    if word_count == 0:
        return {
            "score": 0,
            "rubric": {
                "relevance": 0,
                "technical_correctness": 0,
                "keyword_coverage": 0,
                "completeness": 0,
                "clarity": 0,
            },
            "semantic_similarity": 0.0,
            "matched_keywords": [],
            "missing_keywords": question.get("expected_keywords", []),
            "detected_language": "unknown",
            "language_match": False,
            "feedback": "No answer content was provided.",
            "strengths": [],
            "improvements": ["Provide a spoken or written explanation answering the prompt."],
            "ai_provider": "transparent_rubric",
        }

    # Check gibberish / single repeated word
    unique_ratio = len(set(words)) / max(1, word_count)
    if word_count < 3 or (word_count >= 5 and unique_ratio < 0.25):
        return {
            "score": 8 if word_count >= 2 else 5,
            "rubric": {
                "relevance": 2,
                "technical_correctness": 2,
                "keyword_coverage": 1,
                "completeness": 1,
                "clarity": 2 if word_count >= 2 else 0,
            },
            "semantic_similarity": 0.05,
            "matched_keywords": [],
            "missing_keywords": question.get("expected_keywords", []),
            "detected_language": detect_text_language(cleaned_answer),
            "language_match": True,
            "feedback": _feedback_strings(lang, 8, question.get("expected_keywords", []), word_count)["feedback"],
            "strengths": [],
            "improvements": _feedback_strings(lang, 8, question.get("expected_keywords", []), word_count)["improvements"],
            "ai_provider": "transparent_rubric",
        }

    q_text = question.get("question_text", "")
    ref_text = question.get("reference_answer", "")
    expected_kw: List[str] = question.get("expected_keywords") or []
    target_skill = question.get("target_skill", "")

    answer_lower = cleaned_answer.lower()
    answer_tokens = Counter(words)
    q_tokens = Counter(_tokenize(q_text + " " + target_skill))
    ref_tokens = Counter(_tokenize(ref_text + " " + " ".join(expected_kw)))

    # 1. Semantic Similarity (token cosine + char 3-gram cosine)
    token_sim = _cosine_similarity(answer_tokens, ref_tokens)
    ngram_sim = _cosine_similarity(_char_ngrams(cleaned_answer), _char_ngrams(ref_text + " " + q_text))
    combined_sim = round(min(1.0, (0.65 * token_sim) + (0.35 * ngram_sim)), 3)

    # 2. Keyword Coverage (0-20)
    matched_kw = [kw for kw in expected_kw if kw.lower() in answer_lower]
    if target_skill and target_skill.lower() in answer_lower and target_skill not in matched_kw:
        matched_kw.append(target_skill)
    missing_kw = [kw for kw in expected_kw if kw not in matched_kw]
    kw_ratio = len(matched_kw) / max(1, len(expected_kw))
    keyword_score = round(min(20, kw_ratio * 20))

    # 3. Relevance to Question (0-20)
    q_overlap = _cosine_similarity(answer_tokens, q_tokens)
    relevance_score = round(min(20, 6 + (q_overlap * 14) + (4 if matched_kw else 0)))
    if word_count < 6:
        relevance_score = min(relevance_score, 10)

    # 4. Technical Correctness & Semantic Alignment (0-30)
    technical_score = round(min(30, 8 + (combined_sim * 18) + (kw_ratio * 8)))
    if word_count < 8:
        technical_score = min(technical_score, 14)

    # 5. Completeness (0-15)
    has_example = any(marker in answer_lower for marker in EXAMPLE_MARKERS)
    length_factor = min(1.0, word_count / 45.0)
    completeness_score = round(min(15, (length_factor * 11) + (4 if has_example else 0)))

    # 6. Clarity (0-15)
    sentence_count = len([s for s in re.split(r"[.!?।]+", cleaned_answer) if len(s.strip()) > 3])
    clarity_score = round(min(15, 5 + (unique_ratio * 6) + min(4, sentence_count * 1.5)))

    rubric_total = relevance_score + technical_score + keyword_score + completeness_score + clarity_score
    rubric_total = max(0, min(100, rubric_total))

    detected_lang = detect_text_language(cleaned_answer)
    # In Tamil/Hindi technical interviews, mixing English terms (Latin script) is common,
    # so only flag strong mismatch if English-only interview receives non-English script.
    language_match = True
    if lang == "English" and detected_lang in {"Tamil", "Hindi"}:
        language_match = False

    local_fb = _feedback_strings(lang, rubric_total, missing_kw, word_count)
    evaluation = {
        "score": rubric_total,
        "rubric": {
            "relevance": relevance_score,
            "technical_correctness": technical_score,
            "keyword_coverage": keyword_score,
            "completeness": completeness_score,
            "clarity": clarity_score,
        },
        "semantic_similarity": combined_sim,
        "matched_keywords": matched_kw,
        "missing_keywords": missing_kw,
        "detected_language": detected_lang,
        "language_match": language_match,
        "feedback": local_fb["feedback"],
        "strengths": local_fb["strengths"],
        "improvements": local_fb["improvements"],
        "ai_provider": "transparent_rubric",
    }

    # Optional LLM refinement when API key is configured
    system_prompt = (
        f"You are an objective technical interviewer evaluating a candidate's answer for {job_role} "
        f"in {lang}. Score fairly using the 100-point rubric and return valid JSON only."
    )
    user_prompt = f"""Evaluate the candidate's answer against the rubric and provide feedback in {lang}.
Question: {q_text}
Target Skill: {target_skill}
Expected Keywords: {', '.join(expected_kw)}
Reference Outline: {ref_text}
Candidate Answer: {cleaned_answer}

Return JSON with exact keys:
{{
  "relevance": integer 0-20,
  "technical_correctness": integer 0-30,
  "keyword_coverage": integer 0-20,
  "completeness": integer 0-15,
  "clarity": integer 0-15,
  "feedback": "string in {lang}",
  "strengths": ["string in {lang}"],
  "improvements": ["string in {lang}"]
}}"""

    llm_eval, provider = call_llm_json(system_prompt, user_prompt, timeout=30.0)
    if isinstance(llm_eval, dict):
        try:
            r = max(0, min(20, int(llm_eval.get("relevance", relevance_score))))
            t = max(0, min(30, int(llm_eval.get("technical_correctness", technical_score))))
            k = max(0, min(20, int(llm_eval.get("keyword_coverage", keyword_score))))
            c = max(0, min(15, int(llm_eval.get("completeness", completeness_score))))
            cl = max(0, min(15, int(llm_eval.get("clarity", clarity_score))))
            total = r + t + k + c + cl
            evaluation.update(
                {
                    "score": total,
                    "rubric": {
                        "relevance": r,
                        "technical_correctness": t,
                        "keyword_coverage": k,
                        "completeness": c,
                        "clarity": cl,
                    },
                    "feedback": llm_eval.get("feedback") or evaluation["feedback"],
                    "strengths": llm_eval.get("strengths") or evaluation["strengths"],
                    "improvements": llm_eval.get("improvements") or evaluation["improvements"],
                    "ai_provider": provider,
                }
            )
        except (TypeError, ValueError):
            pass

    return evaluation


def compute_overall_summary(
    answers: List[dict],
    questions: List[dict],
    job_role: str,
    interview_language: str,
) -> dict:
    """
    Calculate Overall Score = (Total Marks Obtained / Maximum Marks) * 100
    and generate overall strengths, weaknesses, suggestions, and learning topics.
    """
    lang = normalize_language(interview_language)
    question_count = max(1, len(questions))
    maximum_score = question_count * 100
    total_score = sum(int(ans.get("score", 0)) for ans in answers)
    percentage = round((total_score / maximum_score) * 100, 2)

    if percentage >= 85:
        performance_level = "Excellent"
    elif percentage >= 70:
        performance_level = "Good"
    elif percentage >= 50:
        performance_level = "Average"
    else:
        performance_level = "Needs Improvement"

    strengths = []
    weaknesses = []
    suggestions = []
    missing_topics = []

    high_scored = [a for a in answers if a.get("score", 0) >= 75]
    low_scored = [a for a in answers if a.get("score", 0) < 60]

    for ans in answers:
        ev = ans.get("evaluation", {})
        missing_topics.extend(ev.get("missing_keywords", []))

    q_lookup = {q["id"]: q for q in questions}
    recommended_topics = list(
        dict.fromkeys(
            [q_lookup[a["question_id"]].get("target_skill", "") for a in low_scored if a["question_id"] in q_lookup]
            + missing_topics
        )
    )
    recommended_topics = [t for t in recommended_topics if t][:6]
    if not recommended_topics:
        recommended_topics = [q.get("target_skill", job_role) for q in questions[:3]]

    if lang == "Tamil":
        if high_scored:
            strengths.append(f"{len(high_scored)} கேள்விகளில் சிறந்த தொழில்நுட்ப அறிவும் தெளிவான பதிலும் அளித்துள்ளீர்கள்.")
        if percentage >= 70:
            strengths.append(f"{job_role} பதவிக்குத் தேவையான அடிப்படை கருத்துகளில் நல்ல புரிதல் உள்ளது.")
        if not strengths:
            strengths.append("நேர்காணலின் அனைத்துப் பகுதிகளிலும் முயற்சி செய்துள்ளீர்கள்.")

        if low_scored:
            weaknesses.append(f"{len(low_scored)} கேள்விகளில் கூடுதல் தொழில்நுட்ப விவரங்கள் மற்றும் உதாரணங்கள் தேவை.")
        if percentage < 75:
            weaknesses.append("பதில்களில் key technical terms மற்றும் real-world examples குறைவாக உள்ளன.")
        if not weaknesses:
            weaknesses.append("System scalability மற்றும் edge-case விளக்கங்களை இன்னும் ஆழப்படுத்தலாம்.")

        suggestions.append("ஒவ்வொரு பதிலிலும் STAR முறை அல்லது project உதாரணத்தை இணைக்கவும்.")
        suggestions.append(f"{', '.join(recommended_topics[:3])} தலைப்புகளில் கூடுதல் பயிற்சி செய்யவும்.")
    elif lang == "Hindi":
        if high_scored:
            strengths.append(f"{len(high_scored)} प्रश्नों में मजबूत तकनीकी समझ और प्रासंगिक उत्तर दिए।")
        if percentage >= 70:
            strengths.append(f"{job_role} भूमिका के मुख्य सिद्धांतों की अच्छी समझ दिखाई दी।")
        if not strengths:
            strengths.append("सभी प्रश्नों का उत्तर देने का अच्छा प्रयास किया।")

        if low_scored:
            weaknesses.append(f"{len(low_scored)} प्रश्नों में अधिक गहराई और व्यावहारिक उदाहरणों की आवश्यकता है।")
        if percentage < 75:
            weaknesses.append("तकनीकी शब्दावली और चरणबद्ध व्याख्या को और बेहतर बनाया जा सकता है।")
        if not weaknesses:
            weaknesses.append("उन्नत स्तर के trade-offs और scalability उदाहरण जोड़कर प्रदर्शन और बेहतर करें।")

        suggestions.append("उत्तरों में वास्तविक प्रोजेक्ट उदाहरण और परिणाम शामिल करें।")
        suggestions.append(f"{', '.join(recommended_topics[:3])} विषयों का अभ्यास करें।")
    else:
        if high_scored:
            strengths.append(f"Demonstrated strong conceptual clarity on {len(high_scored)} of {question_count} questions.")
        if percentage >= 70:
            strengths.append(f"Relevant technical alignment with {job_role} expectations.")
        if not strengths:
            strengths.append("Completed the structured interview workflow consistently.")

        if low_scored:
            weaknesses.append(f"{len(low_scored)} response(s) lacked depth, keyword coverage, or concrete examples.")
        if percentage < 75:
            weaknesses.append("Improve technical terminology precision and explain real-world implementation trade-offs.")
        if not weaknesses:
            weaknesses.append("Continue refining system scalability and edge-case explanations for senior rounds.")

        suggestions.append("Structure answers with concept definition, practical example, and measurable impact.")
        suggestions.append(f"Review and practice: {', '.join(recommended_topics[:3])}.")

    return {
        "total_score": total_score,
        "maximum_score": maximum_score,
        "percentage": percentage,
        "performance_level": performance_level,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
        "recommended_topics": recommended_topics,
    }
