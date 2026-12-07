"""ATS-friendly PDF resumes."""

from io import BytesIO

from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from app.core.exceptions import AppError
from app.schemas.resume import CustomizedResume
from app.services.documents import (
    contact_line,
    date_range,
    has_content,
    register_pdf_fonts,
    skill_lines,
    xml_text,
)


def render_pdf(resume: CustomizedResume) -> bytes:
    if not has_content(resume):
        raise AppError(
            "There is not enough resume content to generate a PDF.",
            status_code=422,
            code="empty_document",
        )

    regular, bold = register_pdf_fonts()
    styles = _styles(regular, bold)
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=resume.contact.name or "Resume",
        author=resume.contact.name or "ResumeAI",
    )
    story: list = []

    if resume.contact.name:
        story.append(Paragraph(xml_text(resume.contact.name), styles["name"]))
    line = contact_line(resume)
    if line:
        story.append(Paragraph(xml_text(line), styles["contact"]))
    story.append(Spacer(1, 8))

    if resume.professional_summary:
        _heading(story, "Professional Summary", styles)
        story.append(Paragraph(xml_text(resume.professional_summary), styles["body"]))

    visible_skills = [(label, values) for label, values in skill_lines(resume.technical_skills) if values]
    if visible_skills:
        _heading(story, "Technical Skills", styles)
        for label, values in visible_skills:
            story.append(
                Paragraph(f"<b>{xml_text(label)}:</b> {xml_text(', '.join(values))}", styles["body"])
            )

    if resume.work_experience:
        _heading(story, "Work Experience", styles)
        for job in resume.work_experience:
            title = " — ".join(part for part in (job.title, job.company) if part)
            meta = "  |  ".join(part for part in (date_range(job.start_date, job.end_date), job.location) if part)
            if title:
                story.append(Paragraph(xml_text(title), styles["item_title"]))
            if meta:
                story.append(Paragraph(xml_text(meta), styles["meta"]))
            for bullet in job.bullets:
                story.append(Paragraph(f"• {xml_text(bullet)}", styles["bullet"]))
            story.append(Spacer(1, 4))

    if resume.projects:
        _heading(story, "Projects", styles)
        for project in resume.projects:
            if project.name:
                story.append(Paragraph(xml_text(project.name), styles["item_title"]))
            if project.technologies:
                story.append(Paragraph(xml_text(", ".join(project.technologies)), styles["meta"]))
            if project.description:
                story.append(Paragraph(xml_text(project.description), styles["body"]))
            for bullet in project.bullets:
                story.append(Paragraph(f"• {xml_text(bullet)}", styles["bullet"]))
            story.append(Spacer(1, 4))

    if resume.education:
        _heading(story, "Education", styles)
        for item in resume.education:
            degree = ", ".join(part for part in (item.degree, item.field) if part)
            title = " — ".join(part for part in (degree, item.institution) if part)
            meta = date_range(item.start_date, item.end_date)
            if title:
                story.append(Paragraph(xml_text(title), styles["item_title"]))
            if meta:
                story.append(Paragraph(xml_text(meta), styles["meta"]))
            if item.details:
                story.append(Paragraph(xml_text(item.details), styles["body"]))

    if resume.certifications:
        _heading(story, "Certifications", styles)
        for item in resume.certifications:
            label = " — ".join(part for part in (item.name, item.issuer) if part)
            if item.date:
                label = f"{label} ({item.date})" if label else item.date
            if label:
                story.append(Paragraph(f"• {xml_text(label)}", styles["bullet"]))

    document.build(story)
    return buffer.getvalue()


def _heading(story: list, title: str, styles: dict) -> None:
    story.append(Spacer(1, 8))
    story.append(Paragraph(xml_text(title).upper(), styles["heading"]))
    story.append(HRFlowable(width="100%", thickness=0.4, color="#222222", spaceBefore=1, spaceAfter=4))


def _styles(regular: str, bold: str) -> dict[str, ParagraphStyle]:
    return {
        "name": ParagraphStyle(
            "Name",
            fontName=bold,
            fontSize=16,
            leading=20,
            textColor="#111111",
            alignment=TA_LEFT,
            spaceAfter=2,
        ),
        "contact": ParagraphStyle(
            "Contact",
            fontName=regular,
            fontSize=9,
            leading=12,
            textColor="#333333",
        ),
        "heading": ParagraphStyle(
            "Heading",
            fontName=bold,
            fontSize=11,
            leading=14,
            textColor="#111111",
            spaceBefore=2,
        ),
        "item_title": ParagraphStyle(
            "ItemTitle",
            fontName=bold,
            fontSize=10.5,
            leading=13,
            textColor="#111111",
            spaceBefore=3,
        ),
        "meta": ParagraphStyle(
            "Meta",
            fontName=regular,
            fontSize=9,
            leading=12,
            textColor="#444444",
            spaceAfter=1,
        ),
        "body": ParagraphStyle(
            "Body",
            fontName=regular,
            fontSize=10,
            leading=13,
            textColor="#222222",
            spaceAfter=2,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            fontName=regular,
            fontSize=10,
            leading=13,
            textColor="#222222",
            leftIndent=12,
            bulletIndent=0,
            spaceAfter=1,
        ),
    }
