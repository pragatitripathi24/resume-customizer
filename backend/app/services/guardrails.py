"""Checks that customized content stays grounded in the original resume."""

import re

from app.schemas.resume import (
    Certification,
    ContactInfo,
    CustomizedResume,
    EducationItem,
    ProjectItem,
    TechnicalSkills,
    WorkExperienceItem,
)
from app.services.contact import extract_contact
from app.services.scoring import build_keyword_analysis, compute_match_score

_GENERIC_ORG_TOKENS = {
    "inc",
    "llc",
    "ltd",
    "corp",
    "company",
    "the",
    "and",
    "group",
    "labs",
    "lab",
}


def apply_guardrails(resume: CustomizedResume, source_text: str, job_description: str) -> CustomizedResume:
    contact = _merge_contact(extract_contact(source_text), resume.contact, source_text)
    skills = _filter_skills(resume.technical_skills, source_text)
    experience = _filter_experience(resume.work_experience, source_text)
    projects = _filter_projects(resume.projects, source_text)
    education = _filter_education(resume.education, source_text)
    certifications = _filter_certifications(resume.certifications, source_text)
    summary = _sanitize_prose(resume.professional_summary, source_text)
    suggestions = _filter_suggestions(resume.improvement_suggestions)

    keywords = build_keyword_analysis(source_text, job_description, resume.keyword_analysis)
    score = compute_match_score(keywords)

    return CustomizedResume(
        contact=contact,
        professional_summary=summary,
        technical_skills=skills,
        work_experience=experience,
        projects=projects,
        education=education,
        certifications=certifications,
        keyword_analysis=keywords,
        match_score=score,
        improvement_suggestions=suggestions,
    )


def appears_in(needle: str, haystack: str) -> bool:
    cleaned = " ".join(needle.split()).strip()
    if len(cleaned) < 2:
        return False
    source = haystack.lower()
    if cleaned.lower() in source:
        return True
    compact_needle = _compact(cleaned)
    if len(compact_needle) >= 3 and compact_needle in _compact(haystack):
        return True
    words = [word for word in re.findall(r"[a-z0-9+#.]{3,}", cleaned.lower()) if word not in _GENERIC_ORG_TOKENS]
    return bool(words) and all(word in source for word in words)


def entity_supported(name: str, source: str) -> bool:
    if appears_in(name, source):
        return True
    tokens = [
        token
        for token in re.findall(r"[A-Za-z0-9]{4,}", name)
        if token.lower() not in _GENERIC_ORG_TOKENS
    ]
    source_lower = source.lower()
    return any(token.lower() in source_lower for token in tokens)


def metrics_supported(text: str, source: str) -> bool:
    """Reject new percentages, decimals, and multi-digit numbers that the resume never stated."""
    source_numbers = set(re.findall(r"\d+(?:\.\d+)?", source))
    for number in re.findall(r"\d+(?:\.\d+)?%?", text):
        bare = number[:-1] if number.endswith("%") else number
        significant = number.endswith("%") or "." in bare or len(bare) >= 2
        if significant and bare not in source_numbers:
            return False
    return True


def _merge_contact(extracted: ContactInfo, model_contact: ContactInfo, source: str) -> ContactInfo:
    """Deterministic contact details win. Model values are kept only if the source contains them."""
    return ContactInfo(
        name=extracted.name or _grounded_field(model_contact.name, source),
        email=extracted.email,
        phone=extracted.phone,
        location=extracted.location or _grounded_field(model_contact.location, source),
        linkedin=extracted.linkedin,
        github=extracted.github,
        website=extracted.website,
    )


def _grounded_field(value: str, source: str) -> str:
    text = " ".join(value.split()).strip()
    if not text or len(text) > 80 or not appears_in(text, source):
        return ""
    return text


def _filter_skills(skills: TechnicalSkills, source: str) -> TechnicalSkills:
    return TechnicalSkills(
        frontend=_unique_supported(skills.frontend, source),
        backend=_unique_supported(skills.backend, source),
        databases=_unique_supported(skills.databases, source),
        tools=_unique_supported(skills.tools, source),
        other=_unique_supported(skills.other, source),
    )


def _filter_experience(items: list[WorkExperienceItem], source: str) -> list[WorkExperienceItem]:
    kept: list[WorkExperienceItem] = []
    for item in items[:12]:
        if not entity_supported(item.company, source) and not entity_supported(item.title, source):
            continue
        bullets = [bullet.strip() for bullet in item.bullets if bullet.strip() and metrics_supported(bullet, source)]
        kept.append(
            item.model_copy(
                update={
                    "company": item.company.strip(),
                    "title": item.title.strip(),
                    "location": item.location.strip() if appears_in(item.location, source) or not item.location else "",
                    "start_date": _supported_date(item.start_date, source),
                    "end_date": _supported_date(item.end_date, source),
                    "bullets": bullets[:8],
                }
            )
        )
    return kept


def _filter_projects(items: list[ProjectItem], source: str) -> list[ProjectItem]:
    kept: list[ProjectItem] = []
    for item in items[:10]:
        if not entity_supported(item.name, source):
            continue
        description = item.description.strip()
        if description and not metrics_supported(description, source):
            description = ""
        bullets = [bullet.strip() for bullet in item.bullets if bullet.strip() and metrics_supported(bullet, source)]
        technologies = _unique_supported(item.technologies, source)
        kept.append(
            item.model_copy(
                update={
                    "description": description,
                    "technologies": technologies[:12],
                    "bullets": bullets[:6],
                }
            )
        )
    return kept


def _filter_education(items: list[EducationItem], source: str) -> list[EducationItem]:
    kept: list[EducationItem] = []
    for item in items[:8]:
        if not entity_supported(item.institution, source) and not entity_supported(item.degree, source):
            continue
        details = item.details.strip()
        if details and not metrics_supported(details, source):
            details = ""
        kept.append(
            item.model_copy(
                update={
                    "field": item.field.strip() if not item.field or appears_in(item.field, source) else "",
                    "start_date": _supported_date(item.start_date, source),
                    "end_date": _supported_date(item.end_date, source),
                    "details": details,
                }
            )
        )
    return kept


def _filter_certifications(items: list[Certification], source: str) -> list[Certification]:
    kept: list[Certification] = []
    for item in items[:12]:
        if not entity_supported(item.name, source):
            continue
        kept.append(
            item.model_copy(
                update={
                    "issuer": item.issuer.strip() if not item.issuer or appears_in(item.issuer, source) else "",
                    "date": _supported_date(item.date, source),
                }
            )
        )
    return kept


def _sanitize_prose(text: str, source: str) -> str:
    chunks = re.split(r"(?<=[.!?])\s+|\s+;\s+|\s+\band\b\s+", text.strip())
    kept: list[str] = []
    for chunk in chunks:
        piece = chunk.strip(" ,")
        if piece and metrics_supported(piece, source):
            kept.append(piece.rstrip("."))
    summary = ". ".join(kept)
    if summary and not summary.endswith("."):
        summary += "."
    return summary[:1200]


def _filter_suggestions(suggestions: list[str]) -> list[str]:
    cleaned: list[str] = []
    for suggestion in suggestions:
        text = " ".join(suggestion.split()).strip()
        if not text:
            continue
        cleaned.append(text[:320])
        if len(cleaned) == 6:
            break
    return cleaned


def _unique_supported(values: list[str], source: str) -> list[str]:
    seen: set[str] = set()
    kept: list[str] = []
    for value in values:
        text = " ".join(value.split()).strip(" ,;/")
        key = text.lower()
        if not text or key in seen or not appears_in(text, source):
            continue
        seen.add(key)
        kept.append(text)
        if len(kept) == 16:
            break
    return kept


def _supported_date(value: str, source: str) -> str:
    text = value.strip()
    if not text:
        return ""
    lowered = text.lower()
    if lowered in {"present", "current", "now"} and re.search(r"\b(present|current|now)\b", source, re.IGNORECASE):
        return text
    years = re.findall(r"\b(?:19|20)\d{2}\b", text)
    if years and any(year not in source for year in years):
        return ""
    if re.search(r"\d", text) and not metrics_supported(text, source):
        return ""
    return text


def _compact(value: str) -> str:
    return re.sub(r"[^a-z0-9+#]", "", value.lower())
