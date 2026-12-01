"""Job description submission endpoint placeholder (expanded with parsing in Phase 10)."""

from fastapi import APIRouter, status
from app.schemas.requests import JobDescriptionCreateRequest
from app.schemas.responses import JobDescriptionResponse

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])


@router.post(
    "",
    response_model=JobDescriptionResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_job_description_placeholder(
    payload: JobDescriptionCreateRequest,
) -> JobDescriptionResponse:
    """Validate an incoming JD JSON payload and return a placeholder acknowledgement."""
    return JobDescriptionResponse(
        status="placeholder_received",
        title=payload.title,
        character_count=len(payload.raw_text),
        message="JD submission placeholder succeeded. Structured parsing & DB persistence come in Phases 7 & 10.",
    )
