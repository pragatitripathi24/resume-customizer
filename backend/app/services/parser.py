"""PDF and DOCX text extraction. Files are read in memory and never stored."""

import logging
import zipfile
from io import BytesIO
from pathlib import Path

import pymupdf
from docx import Document

from app.core.exceptions import AppError
from app.schemas.resume import FileMetadata, ParseResponse
from app.services.contact import extract_contact

logger = logging.getLogger(__name__)

MAX_PDF_PAGES = 40
MAX_DOCX_UNCOMPRESSED_BYTES = 40 * 1024 * 1024


def parse_resume(data: bytes, filename: str, max_bytes: int) -> ParseResponse:
    safe_name = Path(filename or "resume").name
    if len(data) > max_bytes:
        raise AppError(
            f"File is too large. Maximum size is {max_bytes // (1024 * 1024)} MB.",
            status_code=413,
            code="file_too_large",
        )

    extension = Path(safe_name).suffix.lower()
    detected = _detect_type(data, extension)
    try:
        if detected == "pdf":
            text, page_count = _extract_pdf(data)
        else:
            text, page_count = _extract_docx(data), None
    except AppError:
        raise
    except Exception:
        logger.exception("Resume extraction failed for type=%s", detected)
        raise AppError(
            "Could not read this file. It may be corrupted, empty, or password-protected.",
            status_code=422,
            code="extraction_failed",
        ) from None

    cleaned = _clean_text(text)
    if len(cleaned) < 40:
        raise AppError(
            "Could not extract enough text. The file may be empty, scanned, or corrupted.",
            status_code=422,
            code="empty_resume",
        )

    return ParseResponse(
        text=cleaned,
        metadata=FileMetadata(
            filename=safe_name,
            size_bytes=len(data),
            extension=extension,
            detected_type=detected,
            page_count=page_count,
            char_count=len(cleaned),
        ),
        contact=extract_contact(cleaned),
    )


def _detect_type(data: bytes, extension: str) -> str:
    if extension not in {".pdf", ".docx"}:
        raise AppError(
            "Only PDF and DOCX resumes are supported.",
            status_code=400,
            code="unsupported_file_type",
        )
    if not data:
        raise AppError("The uploaded file is empty.", status_code=400, code="empty_file")

    is_pdf = data.startswith(b"%PDF")
    is_docx = _is_docx_zip(data)
    if extension == ".pdf" and not is_pdf:
        raise AppError("This file is not a valid PDF.", status_code=400, code="invalid_file")
    if extension == ".docx" and not is_docx:
        raise AppError("This file is not a valid DOCX document.", status_code=400, code="invalid_file")
    return "pdf" if extension == ".pdf" else "docx"


def _is_docx_zip(data: bytes) -> bool:
    if not data.startswith(b"PK"):
        return False
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            names = set(archive.namelist())
            if "word/document.xml" not in names or "[Content_Types].xml" not in names:
                return False
            if "word/vbaProject.bin" in names:
                raise AppError(
                    "Macro-enabled documents are not supported. Save the resume as a standard DOCX file.",
                    status_code=400,
                    code="unsupported_file_type",
                )
            uncompressed = sum(info.file_size for info in archive.infolist())
            if uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise AppError(
                    "This document is too complex to process safely.",
                    status_code=400,
                    code="invalid_file",
                )
            return True
    except AppError:
        raise
    except zipfile.BadZipFile:
        return False


def _extract_pdf(data: bytes) -> tuple[str, int]:
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise AppError(
            "Could not read this PDF. It may be corrupted or password-protected.",
            status_code=422,
            code="extraction_failed",
        ) from exc

    try:
        if document.needs_pass:
            raise AppError(
                "This PDF is password-protected. Upload an unprotected copy.",
                status_code=422,
                code="password_protected",
            )
        if document.page_count > MAX_PDF_PAGES:
            raise AppError(
                f"PDFs longer than {MAX_PDF_PAGES} pages are not supported.",
                status_code=400,
                code="invalid_file",
            )
        pages: list[str] = []
        for page in document:
            pages.append(page.get_text("text") or "")
        return "\n\n".join(pages), document.page_count
    finally:
        document.close()


def _extract_docx(data: bytes) -> str:
    document = Document(BytesIO(data))
    parts: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = ""
        if paragraph.style is not None and paragraph.style.name:
            style_name = paragraph.style.name.lower()
        if "heading" in style_name:
            parts.append(f"\n{text}\n")
        else:
            parts.append(text)

    for table in document.tables:
        for row in table.rows:
            cells: list[str] = []
            for cell in row.cells:
                value = " ".join(cell.text.split())
                if value and (not cells or cells[-1] != value):
                    cells.append(value)
            if cells:
                parts.append(" | ".join(cells))

    return "\n".join(parts)


def _clean_text(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\x00", " ").splitlines()]
    cleaned: list[str] = []
    blank = 0
    for line in lines:
        if not line.strip():
            blank += 1
            if blank <= 1:
                cleaned.append("")
            continue
        blank = 0
        cleaned.append(line.strip())
    return "\n".join(cleaned).strip()

