"""Individual resume analysis endpoint."""

import uuid
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db import crud
from app.db.database import get_db
from app.services.bulk_screener import BulkScreener
from app.services.gemini_client import GeminiClient
from app.services.jd_parser import JobDescriptionParser

router = APIRouter(tags=["Individual Analysis"])


@router.post("/analyze")
async def analyze_resume(
    provider: str = Form("gemini"),
    job_description: str = Form(...),
    resume_file: UploadFile = File(...),
    x_llm_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Analyze a single resume against a job description with grounded RAG evaluation."""
    if not resume_file.filename or not resume_file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf files are accepted.",
        )

    pdf_bytes = await resume_file.read()
    if len(pdf_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded resume file is empty.",
        )

    # Initialize Gemini client if BYOK key is provided
    gemini_client = None
    if x_llm_api_key and x_llm_api_key.strip():
        gemini_client = GeminiClient(api_key=x_llm_api_key.strip())

    # 1. Create screening session
    session = crud.create_screening_session(db=db, mode="individual", llm_provider=provider)

    # 2. Parse Job Description
    parsed_jd = JobDescriptionParser.parse_with_llm_or_fallback(
        raw_text=job_description,
        llm_client=gemini_client,
    )

    jd_record = crud.create_job_description(
        db=db,
        session_id=session.id,
        raw_text=job_description,
        title=parsed_jd.title,
        parsed_summary=parsed_jd.model_dump(),
    )

    reqs_data = [item.model_dump() for item in parsed_jd.requirements]
    created_reqs = crud.create_job_requirements(db=db, job_description_id=jd_record.id, requirements_data=reqs_data)
    reqs_dicts = [
        {
            "id": r.id,
            "requirement_text": r.requirement_text,
            "category": r.category,
            "priority": r.priority,
        }
        for r in created_reqs
    ]

    # 3. Create candidate entry and process
    candidate_id = str(uuid.uuid4())
    crud.create_candidate(
        db=db,
        session_id=session.id,
        original_filename=resume_file.filename,
        candidate_id=candidate_id,
        file_size_bytes=len(pdf_bytes),
    )

    result = BulkScreener.process_candidate_resume(
        db=db,
        session_id=session.id,
        candidate_id=candidate_id,
        filename=resume_file.filename,
        pdf_bytes=pdf_bytes,
        requirements=reqs_dicts,
        gemini_client=gemini_client,
    )

    result["session_id"] = session.id
    return result
