"""Generate downloadable PDF interview performance reports using ReportLab."""

import io
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _register_unicode_font() -> str:
    """Register a Unicode-capable system font if available (supports Tamil/Hindi on Windows)."""
    candidates = [
        ("Nirmala", Path("C:/Windows/Fonts/Nirmala.ttf")),
        ("NirmalaUI", Path("C:/Windows/Fonts/nirmala.ttf")),
        ("ArialUnicode", Path("C:/Windows/Fonts/arial.ttf")),
    ]
    for font_name, font_path in candidates:
        if font_path.exists():
            try:
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
                return font_name
            except Exception:
                continue
    return "Helvetica"


def build_interview_pdf(result_doc: dict, interview_doc: dict, candidate_name: str, answers: list) -> bytes:
    """Render a structured PDF report for a completed interview."""
    buffer = io.BytesIO()
    font_name = _register_unicode_font()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=42,
        bottomMargin=42,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=18,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=13,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyUnicode",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
    )

    story = []
    story.append(Paragraph("VoxHire AI — Multilingual Interview Evaluation Report", title_style))
    story.append(Spacer(1, 6))

    meta_rows = [
        ["Candidate Name", candidate_name, "Job Role", interview_doc.get("job_role", "")],
        ["Language", interview_doc.get("language", ""), "Interview Type", interview_doc.get("interview_type", "")],
        ["Difficulty", interview_doc.get("difficulty", ""), "Questions", str(len(interview_doc.get("questions", [])))],
        [
            "Overall Score",
            f"{result_doc.get('percentage', 0)}% ({result_doc.get('total_score', 0)}/{result_doc.get('maximum_score', 0)})",
            "Performance Level",
            result_doc.get("performance_level", ""),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[95, 165, 95, 160])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#475569")),
                ("TEXTCOLOR", (2, 0), (2, -1), colors.HexColor("#475569")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)

    for section_title, items in [
        ("Strengths", result_doc.get("strengths", [])),
        ("Areas to Improve", result_doc.get("weaknesses", [])),
        ("Improvement Suggestions", result_doc.get("suggestions", [])),
    ]:
        story.append(Paragraph(section_title, heading_style))
        for item in items:
            story.append(Paragraph(f"• {item}", body_style))

    topics = result_doc.get("recommended_topics", [])
    if topics:
        story.append(Paragraph("Recommended Learning Topics", heading_style))
        story.append(Paragraph(", ".join(topics), body_style))

    story.append(Paragraph("Question-by-Question Breakdown", heading_style))
    q_lookup = {q["id"]: q for q in interview_doc.get("questions", [])}
    ans_lookup = {a["question_id"]: a for a in answers}

    for idx, q in enumerate(interview_doc.get("questions", []), start=1):
        ans = ans_lookup.get(q["id"], {})
        score = ans.get("score", 0)
        story.append(Paragraph(f"<b>Q{idx} ({q.get('category', '')} — Score: {score}/100):</b> {q.get('question_text', '')}", body_style))
        story.append(Paragraph(f"<i>Candidate Answer:</i> {ans.get('answer_text', 'Not answered')}", body_style))
        fb = ans.get("evaluation", {}).get("feedback", "")
        if fb:
            story.append(Paragraph(f"<i>Feedback:</i> {fb}", body_style))
        story.append(Spacer(1, 8))

    doc.build(story)
    return buffer.getvalue()
