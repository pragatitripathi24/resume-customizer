"""Shared helpers for downloadable resumes."""

import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from app.schemas.resume import CustomizedResume, TechnicalSkills

_FONT_CANDIDATES = (
    (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        "DejaVuSans",
        "DejaVuSans-Bold",
    ),
    (
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        "Arial",
        "Arial-Bold",
    ),
    (
        Path("C:/Windows/Fonts/calibri.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf"),
        "Calibri",
        "Calibri-Bold",
    ),
)


def resume_filename(resume: CustomizedResume, extension: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", resume.contact.name).strip("-").lower()
    base = slug[:60] or "resume"
    return f"{base}-optimized.{extension}"


def has_content(resume: CustomizedResume) -> bool:
    skills = resume.technical_skills
    skill_count = sum(len(getattr(skills, field)) for field in ("frontend", "backend", "databases", "tools", "other"))
    return any(
        [
            resume.contact.name,
            resume.professional_summary,
            skill_count,
            resume.work_experience,
            resume.projects,
            resume.education,
            resume.certifications,
        ]
    )


def skill_lines(skills: TechnicalSkills) -> list[tuple[str, list[str]]]:
    return [
        ("Frontend", skills.frontend),
        ("Backend", skills.backend),
        ("Databases", skills.databases),
        ("Tools", skills.tools),
        ("Other", skills.other),
    ]


def contact_line(resume: CustomizedResume) -> str:
    contact = resume.contact
    parts = [contact.location, contact.phone, contact.email, contact.linkedin, contact.github, contact.website]
    return "  |  ".join(part for part in parts if part)


def date_range(start: str, end: str) -> str:
    if start and end:
        return f"{start} – {end}"
    return start or end


def xml_text(value: str) -> str:
    return escape(value or "").replace("\n", "<br/>")


def register_pdf_fonts() -> tuple[str, str]:
    for regular, bold, regular_name, bold_name in _FONT_CANDIDATES:
        if regular.exists() and bold.exists():
            if regular_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(regular_name, str(regular)))
                pdfmetrics.registerFont(TTFont(bold_name, str(bold)))
            return regular_name, bold_name
    return "Helvetica", "Helvetica-Bold"
