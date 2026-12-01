"""Resume upload endpoint placeholder (expanded with PDF/OCR in Phase 8)."""

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from app.schemas.responses import ResumeUploadResponse

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume_placeholder(
    resume_file: UploadFile = File(..., description="Single-column PDF resume"),
) -> ResumeUploadResponse:
    """Validate basic PDF upload metadata and return a placeholder acknowledgement."""
    filename = resume_file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf files are accepted.",
        )

    content = await resume_file.read()
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )

    return ResumeUploadResponse(
        status="placeholder_received",
        filename=filename,
        content_type=resume_file.content_type,
        size_bytes=len(content),
        message="Resume upload placeholder succeeded. Disk storage & PyMuPDF extraction come in Phase 8.",
    )
