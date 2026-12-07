"""Health check."""

from fastapi import APIRouter

from app.config import get_settings
from app.schemas.resume import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service="resume-customizer",
        gemini_configured=bool(settings.gemini_api_key),
        model=settings.gemini_model,
    )
