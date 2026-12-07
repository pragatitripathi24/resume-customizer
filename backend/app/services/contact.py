"""Deterministic contact extraction so identity is not left to the model."""

import re

from app.schemas.resume import ContactInfo

EMAIL_RE = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.IGNORECASE)
PHONE_RE = re.compile(
    r"(?:\+\d{1,3}[\s.\-]?)?(?:\(?\d{2,4}\)?[\s.\-]?)\d{3,4}[\s.\-]?\d{4}"
)
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?", re.IGNORECASE)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_.]+/?", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s<>]+", re.IGNORECASE)
NAME_WORD_RE = re.compile(r"^[A-Za-z][A-Za-z.'\-]*$")
_HEADINGS = {
    "professional summary",
    "summary",
    "experience",
    "work experience",
    "education",
    "skills",
    "technical skills",
    "projects",
    "certifications",
    "contact",
}


def extract_contact(text: str) -> ContactInfo:
    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)
    linkedin_match = LINKEDIN_RE.search(text)
    github_match = GITHUB_RE.search(text)

    website = ""
    for match in URL_RE.finditer(text):
        url = match.group(0).rstrip(".,)")
        lowered = url.lower()
        if "linkedin.com" in lowered or "github.com" in lowered:
            continue
        website = url
        break

    return ContactInfo(
        name=_extract_name(text),
        email=email_match.group(0) if email_match else "",
        phone=_clean_phone(phone_match.group(0)) if phone_match else "",
        location=_extract_location(text),
        linkedin=_normalize_url(linkedin_match.group(0)) if linkedin_match else "",
        github=_normalize_url(github_match.group(0)) if github_match else "",
        website=website,
    )


def _extract_name(text: str) -> str:
    for line in _lines(text)[:8]:
        if any(token in line.lower() for token in ("@", "http", "linkedin", "github", "|")):
            continue
        if PHONE_RE.search(line) or EMAIL_RE.search(line):
            continue
        words = line.split()
        if line.lower() in _HEADINGS or len(line) > 40:
            continue
        if 2 <= len(words) <= 4 and all(NAME_WORD_RE.match(word) for word in words):
            return line
    return ""


def _extract_location(text: str) -> str:
    """Use an early line that looks like City, Region and is not contact data."""
    for line in _lines(text)[:8]:
        lowered = line.lower()
        if any(token in lowered for token in ("@", "http", "|", ":", "skill", "experience", "summary")):
            continue
        if PHONE_RE.search(line):
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 2:
            continue
        if all(
            part
            and 1 <= len(part.split()) <= 3
            and part[0].isalpha()
            and not any(char.isdigit() for char in part)
            for part in parts
        ):
            return line
    return ""


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _clean_phone(value: str) -> str:
    return " ".join(value.split())


def _normalize_url(value: str) -> str:
    url = value.strip().rstrip("/")
    if url.lower().startswith("http"):
        return url
    return f"https://{url}"
