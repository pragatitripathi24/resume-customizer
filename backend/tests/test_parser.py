"""Parser and upload validation tests."""

from io import BytesIO

import pymupdf
from docx import Document

from app.services.parser import parse_resume


RESUME = """Ada Lovelace
London, UK
ada@example.com | +44 20 7946 0991
https://linkedin.com/in/ada-lovelace
https://github.com/ada

Professional Summary
Software engineer with experience building Python APIs and React interfaces.

Experience
Analytical Engines — Software Engineer
2019 - Present
- Built a Python API used by 12 internal teams.
- Improved page load by 30% with React.

Skills
Python, React, PostgreSQL, Docker

Projects
Difference Engine
Built an analytics dashboard with Python and PostgreSQL.

Education
University of London — BSc Mathematics
2015 - 2019

Certifications
AWS Cloud Practitioner, Amazon, 2021
"""


def _pdf_bytes(text: str = RESUME) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    payload = document.tobytes()
    document.close()
    return payload


def _docx_bytes(text: str = RESUME) -> bytes:
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_parse_pdf_extracts_text_and_contact():
    parsed = parse_resume(_pdf_bytes(), "ada.pdf", 10 * 1024 * 1024)
    assert "Python" in parsed.text
    assert parsed.metadata.detected_type == "pdf"
    assert parsed.metadata.page_count == 1
    assert parsed.contact.email == "ada@example.com"
    assert parsed.contact.name == "Ada Lovelace"
    assert "ada-lovelace" in parsed.contact.linkedin


def test_parse_docx_extracts_text():
    parsed = parse_resume(_docx_bytes(), "ada.docx", 10 * 1024 * 1024)
    assert "Difference Engine" in parsed.text
    assert parsed.metadata.detected_type == "docx"
    assert parsed.metadata.page_count is None


def test_reject_wrong_extension(client):
    response = client.post(
        "/api/v1/resume/parse",
        files={"file": ("notes.txt", b"hello resume text " * 5, "text/plain")},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "unsupported_file_type"


def test_reject_fake_pdf(client):
    response = client.post(
        "/api/v1/resume/parse",
        files={"file": ("resume.pdf", b"not really a pdf", "application/pdf")},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_file"


def test_reject_corrupted_pdf(client):
    response = client.post(
        "/api/v1/resume/parse",
        files={"file": ("resume.pdf", b"%PDF-1.4\nthis is garbage", "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["code"] in {"extraction_failed", "empty_resume"}


def test_reject_empty_pdf_page(client):
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    response = client.post(
        "/api/v1/resume/parse",
        files={"file": ("blank.pdf", payload, "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "empty_resume"


def test_reject_large_upload(client, monkeypatch):
    monkeypatch.setenv("MAX_FILE_SIZE_MB", "1")
    from app.config import get_settings

    get_settings.cache_clear()
    payload = b"%PDF-1.4\n" + (b"0" * (1024 * 1024 + 20))
    response = client.post(
        "/api/v1/resume/parse",
        files={"file": ("big.pdf", payload, "application/pdf")},
    )
    assert response.status_code == 413
    assert response.json()["code"] == "file_too_large"


def test_valid_pdf_upload_endpoint(client):
    response = client.post(
        "/api/v1/resume/parse",
        files={"file": ("ada.pdf", _pdf_bytes(), "application/octet-stream")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["detected_type"] == "pdf"
    assert "React" in body["text"]


def test_valid_docx_upload_endpoint(client):
    response = client.post(
        "/api/v1/resume/parse",
        files={
            "file": (
                "ada.docx",
                _docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 200
    assert response.json()["contact"]["email"] == "ada@example.com"
