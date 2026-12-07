"""Gemini resume customization. The API key never leaves this service."""

import json
import logging
import re

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.core.exceptions import AppError, LLMError
from app.schemas.resume import CustomizationOptions, CustomizedResume
from app.services.guardrails import apply_guardrails

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert technical recruiter, ATS optimization specialist, and professional resume writer.

Your responsibility is to customize the candidate's existing resume for the provided job description.

STRICT RULES:
1. Never fabricate information.
2. Never invent work experience, companies, job titles, projects, certifications, education, achievements, or technologies.
3. Never add skills that are not supported by the original resume.
4. Preserve factual accuracy, dates, names, metrics, and employment history.
5. Do not exaggerate the candidate's experience.
6. Improve wording without changing the actual meaning.
7. Use relevant keywords from the job description naturally.
8. Prioritize relevant skills and experience.
9. Avoid keyword stuffing.
10. Keep the resume professional, concise, and ATS-friendly.
11. Do not change the candidate's identity or contact information.
12. If information is missing, leave it missing. Use empty strings or empty lists. Do not guess.

CUSTOMIZATION TASKS:
- Professional summary: when asked to rewrite, align it with the job while staying factual and concise. When asked to preserve, keep the original meaning and wording as closely as possible.
- Technical skills: use only skills already present in the resume. When asked to optimize, prioritize skills relevant to the job and group them into frontend, backend, databases, tools, and other. When not optimizing, still group existing skills without adding any.
- Work experience: when asked to improve bullets, rewrite existing bullets with strong action verbs, keep every original fact and number, and reorder bullets by relevance. When not asked, keep bullets close to the original wording. Do not create employers or titles.
- Projects: highlight relevant projects, improve descriptions, and preserve the real technologies and contributions. Do not invent projects.
- Keywords: identify important job-description keywords. Put keywords already supported by the resume in matched_keywords. Put keywords that are not demonstrated in missing_keywords. Put high-value missing keywords the candidate might add only if true in suggested_keywords. Never insert unsupported keywords into the resume itself.
- ATS: use clear, standard content. Do not add tables, icons, or graphics in the text.

Contact fields must be copied from the resume text only. Leave a contact field blank when the resume does not contain it.
match_score must be an integer from 0 to 100 estimating relevance. It will be recalculated by the server.
improvement_suggestions must be actionable and must not tell the candidate to invent experience. Mention gaps only as optional improvements if the candidate truly has that experience.
"""


class GeminiCustomizer:
    def __init__(self, settings: Settings | None = None, client: genai.Client | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = client

    def customize(
        self,
        *,
        resume_text: str,
        job_description: str,
        options: CustomizationOptions,
        regenerate: bool,
    ) -> CustomizedResume:
        if not self.settings.gemini_api_key:
            raise AppError(
                "AI customization is not configured. Add GEMINI_API_KEY on the server.",
                status_code=503,
                code="ai_not_configured",
            )

        prompt = _build_user_prompt(resume_text, job_description, options, regenerate)
        raw_resume = self._generate(prompt, temperature=0.7 if regenerate else 0.3)
        try:
            parsed = _coerce_resume(raw_resume)
        except (ValidationError, ValueError, json.JSONDecodeError):
            logger.info("Gemini response failed validation; requesting a corrected JSON payload")
            repaired = self._generate(
                prompt + "\n\nThe previous response was not valid for the required schema. Return the corrected resume only.",
                temperature=0.1,
            )
            try:
                parsed = _coerce_resume(repaired)
            except (ValidationError, ValueError, json.JSONDecodeError) as exc:
                logger.warning("Gemini response remained invalid after repair: %s", exc.__class__.__name__)
                raise LLMError(
                    "The AI returned an unexpected response. Please try again.",
                    code="invalid_llm_response",
                ) from None

        return apply_guardrails(parsed, resume_text, job_description)

    def _generate(self, prompt: str, temperature: float) -> CustomizedResume | dict | str:
        try:
            response = self._get_client().models.generate_content(
                model=self.settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=temperature,
                    max_output_tokens=8192,
                    response_mime_type="application/json",
                    response_schema=CustomizedResume,
                    http_options=types.HttpOptions(
                        timeout=self.settings.gemini_timeout_seconds * 1000,
                        retry_options=types.HttpRetryOptions(
                            attempts=2,
                            initial_delay=1.0,
                            http_status_codes=[408, 429, 500, 502, 503, 504],
                        ),
                    ),
                ),
            )
        except Exception as exc:
            raise _map_llm_exception(exc) from None

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, CustomizedResume):
            return parsed
        if isinstance(parsed, dict):
            return parsed
        text = getattr(response, "text", None)
        if text:
            return text
        logger.info("Gemini returned an empty payload")
        raise LLMError("The AI service returned an empty response. Please try again.")

    def _get_client(self) -> genai.Client:
        if self._client is not None:
            return self._client
        self._client = genai.Client(api_key=self.settings.gemini_api_key)
        return self._client


def _build_user_prompt(
    resume_text: str,
    job_description: str,
    options: CustomizationOptions,
    regenerate: bool,
) -> str:
    summary_mode = "Rewrite the summary for this job." if options.customize_summary else "Preserve the summary wording."
    skills_mode = (
        "Prioritize and regroup skills that already appear in the resume."
        if options.optimize_skills
        else "Group existing skills without reordering aggressively."
    )
    experience_mode = (
        "Rewrite experience and project bullets for clarity and relevance. Keep every fact and metric."
        if options.improve_experience
        else "Keep experience and project wording close to the original."
    )
    keyword_mode = (
        "Weave supported job keywords into rewritten text naturally. Do not force unsupported terms."
        if options.optimize_ats_keywords
        else "Do not optimize wording for keywords. Still report the keyword analysis."
    )
    variant = (
        "This is an alternative version. Vary sentence structure and bullet order where it stays equally accurate."
        if regenerate
        else "Produce the strongest accurate version."
    )
    return (
        f"{variant}\n\n"
        "CUSTOMIZATION OPTIONS\n"
        f"- Summary: {summary_mode}\n"
        f"- Skills: {skills_mode}\n"
        f"- Experience and projects: {experience_mode}\n"
        f"- ATS keywords: {keyword_mode}\n\n"
        "JOB DESCRIPTION\n"
        f"{job_description}\n\n"
        "ORIGINAL RESUME\n"
        f"{resume_text}"
    )


def _coerce_resume(payload: CustomizedResume | dict | str) -> CustomizedResume:
    if isinstance(payload, CustomizedResume):
        return payload
    if isinstance(payload, BaseModel):
        return CustomizedResume.model_validate(payload.model_dump())
    if isinstance(payload, dict):
        return CustomizedResume.model_validate(payload)
    text = payload.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    return CustomizedResume.model_validate(json.loads(text))


def _map_llm_exception(exc: Exception) -> AppError:
    status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    try:
        status_code = int(status) if status is not None else None
    except (TypeError, ValueError):
        status_code = None

    message = str(exc).lower()
    logger.warning("Gemini request failed type=%s status=%s", exc.__class__.__name__, status_code)

    if status_code in {401, 403} or "api key" in message or "permission" in message:
        return LLMError(
            "The AI service rejected the server API key. Check the backend configuration.",
            code="ai_auth_error",
        )
    if status_code == 429 or "resource_exhausted" in message or "quota" in message:
        return LLMError("The AI service is busy right now. Please wait a moment and try again.", code="ai_rate_limited")
    if status_code == 404 or ("model" in message and any(token in message for token in ("not found", "unsupported", "invalid"))):
        return LLMError(
            "The configured Gemini model is unavailable. Update GEMINI_MODEL on the server.",
            code="ai_model_error",
        )
    if "timeout" in message or "timed out" in message or status_code == 408:
        return LLMError("The AI request timed out. Please try again.", code="ai_timeout")
    return LLMError("The AI service could not customize the resume. Please try again.")
