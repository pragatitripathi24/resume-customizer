"""Customization, validation, and download API tests."""

import json

import pymupdf
from docx import Document
from io import BytesIO

from app.core.exceptions import LLMError
from app.schemas.resume import CustomizedResume, TechnicalSkills, WorkExperienceItem

JOB = (
    "We are hiring a backend engineer who will design Python services, PostgreSQL schemas, "
    "and Docker based deployments. Experience with FastAPI and REST APIs is important. "
    "Kubernetes is a plus for this platform team."
)

RESUME = (
    "Ada Lovelace\nada@example.com\nSoftware engineer. "
    "Analytical Engines, Software Engineer, 2019-Present. "
    "Built Python services and PostgreSQL schemas. Used Docker and FastAPI. "
    "University of London, BSc Mathematics."
)


def _sample_resume() -> CustomizedResume:
    return CustomizedResume(
        contact={"name": "Ada Lovelace", "email": "ada@example.com"},
        professional_summary="Software engineer who builds Python services and PostgreSQL schemas.",
        technical_skills=TechnicalSkills(backend=["Python", "FastAPI"], databases=["PostgreSQL"], tools=["Docker"]),
        work_experience=[
            WorkExperienceItem(
                company="Analytical Engines",
                title="Software Engineer",
                start_date="2019",
                end_date="Present",
                bullets=["Built Python services backed by PostgreSQL.", "Packaged deployments with Docker."],
            )
        ],
        education=[{"institution": "University of London", "degree": "BSc Mathematics"}],
        keyword_analysis={
            "matched_keywords": ["Python", "PostgreSQL", "Docker", "FastAPI"],
            "missing_keywords": ["Kubernetes"],
            "suggested_keywords": ["Kubernetes"],
        },
        match_score=80,
        improvement_suggestions=["Add a metric to the Python services bullet if you have one."],
    )


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["gemini_configured"] is False
    assert "api_key" not in json.dumps(body).lower()


def test_empty_job_description(client):
    response = client.post(
        "/api/v1/resume/customize",
        json={"job_description": "   ", "resume_text": RESUME, "options": {}},
    )
    assert response.status_code == 422
    assert "job description" in response.json()["detail"].lower()


def test_short_job_description(client):
    response = client.post(
        "/api/v1/resume/customize",
        json={"job_description": "Need a Python developer", "resume_text": RESUME, "options": {}},
    )
    assert response.status_code == 422
    assert "too short" in response.json()["detail"].lower()


def test_customize_requires_configuration(client):
    response = client.post(
        "/api/v1/resume/customize",
        json={"job_description": JOB, "resume_text": RESUME, "options": {"customize_summary": True}},
    )
    assert response.status_code == 503
    assert response.json()["code"] == "ai_not_configured"


def test_customize_success_uses_service_result(client, monkeypatch):
    sample = _sample_resume()

    def _fake(self, **kwargs):
        assert kwargs["job_description"] == JOB
        assert kwargs["regenerate"] is True
        return sample

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.resume.GeminiCustomizer.customize", _fake)
    response = client.post(
        "/api/v1/resume/customize",
        json={
            "job_description": JOB,
            "resume_text": RESUME,
            "options": {
                "customize_summary": True,
                "optimize_skills": True,
                "improve_experience": False,
                "optimize_ats_keywords": True,
            },
            "regenerate": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["contact"]["name"] == "Ada Lovelace"
    assert "Python" in body["technical_skills"]["backend"]
    assert body["match_score"] == 80


def test_gemini_failure_is_safe(client, monkeypatch):
    def _boom(self, **kwargs):
        raise LLMError("The AI service could not customize the resume. Please try again.")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.resume.GeminiCustomizer.customize", _boom)
    response = client.post(
        "/api/v1/resume/customize",
        json={"job_description": JOB, "resume_text": RESUME},
    )
    assert response.status_code == 502
    assert "traceback" not in response.text.lower()
    assert "test-key" not in response.text


def test_invalid_llm_payload_is_reported(client, monkeypatch):
    class _Broken:
        def generate_content(self, **kwargs):
            class _Response:
                parsed = None
                text = "not-json"

            return _Response()

    class _Client:
        models = _Broken()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    from app.config import get_settings
    from app.services.gemini import GeminiCustomizer

    get_settings.cache_clear()
    customizer = GeminiCustomizer(settings=get_settings(), client=_Client())
    original = GeminiCustomizer.customize

    def _call(self, **kwargs):
        return original(customizer, **kwargs)

    monkeypatch.setattr("app.api.routes.resume.GeminiCustomizer.customize", _call)
    response = client.post(
        "/api/v1/resume/customize",
        json={"job_description": JOB, "resume_text": RESUME},
    )
    assert response.status_code == 502
    assert response.json()["code"] == "invalid_llm_response"


def test_pdf_and_docx_downloads_contain_generated_content(client):
    payload = {"resume": _sample_resume().model_dump()}
    pdf = client.post("/api/v1/resume/download/pdf", json=payload)
    docx = client.post("/api/v1/resume/download/docx", json=payload)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
    assert "ada-lovelace-optimized.pdf" in pdf.headers["content-disposition"]

    assert docx.status_code == 200
    assert "ada-lovelace-optimized.docx" in docx.headers["content-disposition"]

    opened = pymupdf.open(stream=pdf.content, filetype="pdf")
    text = "\n".join(page.get_text("text") for page in opened)
    opened.close()
    assert "Ada Lovelace" in text
    assert "PostgreSQL" in text
    assert "PROFESSIONAL SUMMARY" in text

    document = Document(BytesIO(docx.content))
    doc_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Analytical Engines" in doc_text
    assert "Kubernetes" not in doc_text
