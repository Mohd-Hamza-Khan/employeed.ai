import io
import os
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle


FONT_NAME = "DejaVuSans"
FONT_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "..", "..", "fonts", "DejaVuSans.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _ensure_font() -> str:
    if FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return FONT_NAME
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont(FONT_NAME, path))
            return FONT_NAME
    return "Helvetica"


def build_handbook_pdf(analysis: dict) -> io.BytesIO:
    font = _ensure_font()
    buffer = io.BytesIO()

    def draw_header_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawString(1.8 * cm, A4[1] - 1.2 * cm, f"employeed.ai  |  {analysis['target_role']} @ {analysis['company_name']}")
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Page {doc.page}")
        canvas.restoreState()

    frame = Frame(1.8 * cm, 1.8 * cm, A4[0] - 3.6 * cm, A4[1] - 3.6 * cm, id="normal")
    template = PageTemplate(id="handbook", frames=[frame], onPage=draw_header_footer)
    doc = BaseDocTemplate(buffer, pagesize=A4, pageTemplates=[template], title=f"{analysis['target_role']} Prep Handbook")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("HTitle", parent=styles["Title"], fontName=font, fontSize=20, textColor=colors.HexColor("#0f172a"), spaceAfter=6)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontName=font, fontSize=13, textColor=colors.HexColor("#1d4ed8"), spaceBefore=14, spaceAfter=6)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontName=font, fontSize=9.5, leading=14, textColor=colors.HexColor("#1e293b"), spaceAfter=4)

    story = [
        Paragraph(escape(f"Career Preparation Handbook: {analysis['target_role']}"), title_style),
        Paragraph(escape(f"Target Company: {analysis['company_name']}  |  Candidate: {analysis.get('candidate_name', 'Candidate')}"), body_style),
        Spacer(1, 10),
    ]

    score_data = [
        ["Readiness Score", "ATS Match Score", "Missing Skills Count"],
        [f"{analysis.get('readiness_score', 0)}/100", f"{analysis.get('ats_score', 0)}/100", str(len(analysis.get("missing_skills", [])))],
    ]
    tbl = Table(score_data, colWidths=[5.6 * cm, 5.6 * cm, 5.6 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, 1), 13),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(tbl)

    def add_list_section(heading: str, items: list[str]):
        story.append(Paragraph(escape(heading), h2_style))
        for item in items:
            story.append(Paragraph(f"• {escape(str(item))}", body_style))

    add_list_section("Matched Skills", analysis.get("matched_skills", []))
    add_list_section("Skill Gaps to Close", analysis.get("missing_skills", []))
    add_list_section("Actionable Improvement Plan", analysis.get("improvement_suggestions", []))

    research = analysis.get("company_research", {})
    if research:
        story.append(Paragraph("Company & Role Research", h2_style))
        story.append(Paragraph(escape(research.get("overview", "")), body_style))
        for bullet in research.get("interview_focus", []):
            story.append(Paragraph(f"• {escape(bullet)}", body_style))

    questions = analysis.get("interview_questions", {})
    add_list_section("Technical Interview Questions", questions.get("technical", []))
    add_list_section("HR & Behavioral Questions", questions.get("hr", []))

    handbook = analysis.get("study_handbook", {})
    if handbook.get("key_topics"):
        add_list_section("Study Notes & Key Topics", handbook["key_topics"])

    if analysis.get("tailored_resume"):
        story.append(Paragraph("Tailored Resume Draft", h2_style))
        for line in analysis["tailored_resume"].splitlines():
            if line.strip():
                story.append(Paragraph(escape(line.strip()), body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
