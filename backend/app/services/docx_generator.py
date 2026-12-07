"""Editable DOCX resumes."""

from io import BytesIO

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from app.core.exceptions import AppError
from app.schemas.resume import CustomizedResume
from app.services.documents import contact_line, date_range, has_content, skill_lines


def render_docx(resume: CustomizedResume) -> bytes:
    if not has_content(resume):
        raise AppError(
            "There is not enough resume content to generate a DOCX.",
            status_code=422,
            code="empty_document",
        )

    document = Document()
    _set_document_defaults(document)

    if resume.contact.name:
        _add_text(document, resume.contact.name, size=16, bold=True, space_after=2)
    line = contact_line(resume)
    if line:
        _add_text(document, line, size=10, color=RGBColor(0x33, 0x33, 0x33), space_after=8)

    if resume.professional_summary:
        _add_heading(document, "Professional Summary")
        _add_text(document, resume.professional_summary, size=11, space_after=6)

    visible_skills = [(label, values) for label, values in skill_lines(resume.technical_skills) if values]
    if visible_skills:
        _add_heading(document, "Technical Skills")
        for label, values in visible_skills:
            paragraph = document.add_paragraph()
            _format_paragraph(paragraph, space_after=2)
            label_run = paragraph.add_run(f"{label}: ")
            label_run.bold = True
            label_run.font.name = "Calibri"
            label_run.font.size = Pt(11)
            value_run = paragraph.add_run(", ".join(values))
            value_run.font.name = "Calibri"
            value_run.font.size = Pt(11)

    if resume.work_experience:
        _add_heading(document, "Work Experience")
        for job in resume.work_experience:
            title = " — ".join(part for part in (job.title, job.company) if part)
            meta = "  |  ".join(part for part in (date_range(job.start_date, job.end_date), job.location) if part)
            if title:
                _add_text(document, title, size=11, bold=True, space_before=4, space_after=0)
            if meta:
                _add_text(document, meta, size=10, color=RGBColor(0x44, 0x44, 0x44), space_after=2)
            for bullet in job.bullets:
                _add_bullet(document, bullet)

    if resume.projects:
        _add_heading(document, "Projects")
        for project in resume.projects:
            if project.name:
                _add_text(document, project.name, size=11, bold=True, space_before=4, space_after=0)
            if project.technologies:
                _add_text(
                    document,
                    ", ".join(project.technologies),
                    size=10,
                    color=RGBColor(0x44, 0x44, 0x44),
                    space_after=2,
                )
            if project.description:
                _add_text(document, project.description, size=11, space_after=2)
            for bullet in project.bullets:
                _add_bullet(document, bullet)

    if resume.education:
        _add_heading(document, "Education")
        for item in resume.education:
            degree = ", ".join(part for part in (item.degree, item.field) if part)
            title = " — ".join(part for part in (degree, item.institution) if part)
            if title:
                _add_text(document, title, size=11, bold=True, space_before=4, space_after=0)
            meta = date_range(item.start_date, item.end_date)
            if meta:
                _add_text(document, meta, size=10, color=RGBColor(0x44, 0x44, 0x44), space_after=2)
            if item.details:
                _add_text(document, item.details, size=11, space_after=2)

    if resume.certifications:
        _add_heading(document, "Certifications")
        for item in resume.certifications:
            label = " — ".join(part for part in (item.name, item.issuer) if part)
            if item.date:
                label = f"{label} ({item.date})" if label else item.date
            if label:
                _add_bullet(document, label)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _set_document_defaults(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")


def _add_heading(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    _format_paragraph(paragraph, space_before=10, space_after=2)
    run = paragraph.add_run(text.upper())
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    # Bottom border keeps section breaks readable without graphics.
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.makeelement(qn("w:pBdr"), {})
    bottom = p_bdr.makeelement(
        qn("w:bottom"),
        {
            qn("w:val"): "single",
            qn("w:sz"): "6",
            qn("w:space"): "1",
            qn("w:color"): "222222",
        },
    )
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _add_text(
    document: Document,
    text: str,
    *,
    size: int,
    bold: bool = False,
    color: RGBColor | None = None,
    space_before: int = 0,
    space_after: int = 2,
) -> None:
    paragraph = document.add_paragraph()
    _format_paragraph(paragraph, space_before=space_before, space_after=space_after)
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color


def _add_bullet(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    _format_paragraph(paragraph, space_after=1)
    paragraph.paragraph_format.left_indent = Inches(0.2)
    run = paragraph.add_run(f"• {text}")
    run.font.name = "Calibri"
    run.font.size = Pt(11)


def _format_paragraph(paragraph, *, space_before: int = 0, space_after: int = 2) -> None:
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after = Pt(space_after)
    fmt.line_spacing_rule = WD_LINE_SPACING.SINGLE
    fmt.line_spacing = 1.05
