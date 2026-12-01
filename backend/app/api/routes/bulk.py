"""HR bulk screening endpoint for processing up to 20 resumes."""

import uuid
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db import crud
from app.db.database import get_db
from app.services.bulk_screener import BulkScreener
from app.services.gemini_client import GeminiClient
from app.services.jd_parser import JobDescriptionParser

router = APIRouter(tags=["HR Bulk Screening"])


@router.post("/bulk-screen")
async def bulk_screen(
    provider: str = Form("gemini"),
    job_description: str = Form(...),
    resumes: list[UploadFile] = File(...),
    x_llm_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Process a batch of resumes (10-20) against a single Job Description."""
    if not resumes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one PDF resume must be uploaded.",
        )

    if len(resumes) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 20 resumes allowed per bulk screening session.",
        )

    # Initialize Gemini client if BYOK key is supplied
    gemini_client = None
    if x_llm_api_key and x_llm_api_key.strip():
        gemini_client = GeminiClient(api_key=x_llm_api_key.strip())

    # 1. Create screening session
    session = crud.create_screening_session(db=db, mode="bulk", llm_provider=provider)

    # 2. Parse Job Description ONCE for the entire batch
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

    ranked_candidates = []
    unassessed_candidates = []

    # 3. Process each candidate independently in loop
    for file in resumes:
        candidate_id = str(uuid.uuid4())
        filename = file.filename or "unknown.pdf"

        if not filename.lower().endswith(".pdf"):
            unassessed_candidates.append({
                "candidate_id": candidate_id,
                "filename": filename,
                "processing_status": "extraction_error",
                "reason": "Only .pdf files are accepted.",
            })
            continue

        pdf_bytes = await file.read()
        if len(pdf_bytes) == 0:
            unassessed_candidates.append({
                "candidate_id": candidate_id,
                "filename": filename,
                "processing_status": "extraction_error",
                "reason": "Uploaded file is empty.",
            })
            continue

        crud.create_candidate(
            db=db,
            session_id=session.id,
            original_filename=filename,
            candidate_id=candidate_id,
            file_size_bytes=len(pdf_bytes),
        )

        res = BulkScreener.process_candidate_resume(
            db=db,
            session_id=session.id,
            candidate_id=candidate_id,
            filename=filename,
            pdf_bytes=pdf_bytes,
            requirements=reqs_dicts,
            gemini_client=gemini_client,
        )

        if res.get("processing_status") == "scored":
            res["session_id"] = session.id
            ranked_candidates.append(res)
        else:
            unassessed_candidates.append(res)

    # Rank assessable candidates by total score descending
    ranked_candidates.sort(
        key=lambda c: c.get("score", {}).get("total_score") or 0.0,
        reverse=True,
    )

    return {
        "session_id": session.id,
        "job_title": parsed_jd.title,
        "total_uploaded": len(resumes),
        "ranked_candidates": ranked_candidates,
        "unassessed_candidates": unassessed_candidates,
    }
