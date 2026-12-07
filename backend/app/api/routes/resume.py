"""Resume parsing, customization, and download routes."""

import asyncio
import logging
from urllib.parse import quote

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import Response

from app.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import enforce_rate_limit
from app.schemas.resume import CustomizeRequest, DownloadRequest, ParseResponse
from app.services.docx_generator import render_docx
from app.services.documents import resume_filename
from app.services.gemini import GeminiCustomizer
from app.services.parser import parse_resume
from app.services.pdf_generator import render_pdf

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/parse", response_model=ParseResponse)
async def parse_resume_endpoint(request: Request, file: UploadFile = File(...)) -> ParseResponse:
    enforce_rate_limit(request, "parse")
    settings = get_settings()
    payload = await _read_upload(file, settings.max_file_size_bytes)
    filename = file.filename or "resume"
    logger.info("Parsing resume name=%s bytes=%s", filename, len(payload))
    parsed = parse_resume(payload, filename, settings.max_file_size_bytes)
    logger.info(
        "Parsed resume type=%s chars=%s",
        parsed.metadata.detected_type,
        parsed.metadata.char_count,
    )
    return parsed


@router.post("/customize")
async def customize_resume(body: CustomizeRequest, request: Request):
    enforce_rate_limit(request, "customize")
    logger.info(
        "Customizing resume chars=%s jd_chars=%s regenerate=%s",
        len(body.resume_text),
        len(body.job_description),
        body.regenerate,
    )
    customizer = GeminiCustomizer()
    result = await asyncio.to_thread(
        customizer.customize,
        resume_text=body.resume_text,
        job_description=body.job_description,
        options=body.options,
        regenerate=body.regenerate,
    )
    logger.info("Customization complete score=%s", result.match_score)
    return result


@router.post("/download/pdf")
async def download_pdf(body: DownloadRequest, request: Request) -> Response:
    enforce_rate_limit(request, "download")
    try:
        content = render_pdf(body.resume)
    except AppError:
        raise
    except Exception:
        logger.exception("PDF generation failed")
        raise AppError(
            "The PDF could not be generated. Please try again.",
            status_code=500,
            code="pdf_failed",
        ) from None
    return _file_response(content, resume_filename(body.resume, "pdf"), "application/pdf")


@router.post("/download/docx")
async def download_docx(body: DownloadRequest, request: Request) -> Response:
    enforce_rate_limit(request, "download")
    try:
        content = render_docx(body.resume)
    except AppError:
        raise
    except Exception:
        logger.exception("DOCX generation failed")
        raise AppError(
            "The DOCX could not be generated. Please try again.",
            status_code=500,
            code="docx_failed",
        ) from None
    media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return _file_response(content, resume_filename(body.resume, "docx"), media_type)


async def _read_upload(upload: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    size = 0
    try:
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                raise AppError(
                    f"File is too large. Maximum size is {max_bytes // (1024 * 1024)} MB.",
                    status_code=413,
                    code="file_too_large",
                )
            chunks.append(chunk)
    finally:
        await upload.close()
    return b"".join(chunks)


def _file_response(content: bytes, filename: str, media_type: str) -> Response:
    quoted = quote(filename)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quoted}"},
    )
