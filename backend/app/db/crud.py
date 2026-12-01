"""CRUD operations for AI Resume Analyzer database records."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    Candidate,
    CandidateScore,
    JobDescription,
    JobRequirement,
    RequirementAssessment,
    ResumeDocument,
    ScreeningSession,
)


def create_screening_session(db: Session, mode: str = "individual", llm_provider: str = "gemini") -> ScreeningSession:
    """Create a new screening session."""
    session = ScreeningSession(mode=mode, llm_provider=llm_provider, status="processing")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_screening_session(db: Session, session_id: str) -> ScreeningSession | None:
    """Retrieve a screening session by ID."""
    stmt = select(ScreeningSession).where(ScreeningSession.id == session_id)
    return db.execute(stmt).scalar_one_or_none()


def create_job_description(
    db: Session,
    session_id: str,
    raw_text: str,
    title: str | None = None,
    parsed_summary: dict | None = None,
) -> JobDescription:
    """Create a job description linked to a session."""
    jd = JobDescription(
        session_id=session_id,
        raw_text=raw_text,
        title=title,
        parsed_summary=parsed_summary or {},
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return jd


def create_job_requirements(
    db: Session,
    job_description_id: str,
    requirements_data: list[dict],
) -> list[JobRequirement]:
    """Bulk create parsed job requirements for a job description."""
    requirements = []
    for item in requirements_data:
        req = JobRequirement(
            job_description_id=job_description_id,
            category=item.get("category", "skill"),
            priority=item.get("priority", "required"),
            requirement_text=item["requirement_text"],
            normalized_key=item.get("normalized_key"),
        )
        db.add(req)
        requirements.append(req)
    db.commit()
    for req in requirements:
        db.refresh(req)
    return requirements


def create_candidate(
    db: Session,
    session_id: str,
    original_filename: str,
    candidate_id: str | None = None,
    stored_file_path: str | None = None,
    file_hash: str | None = None,
    file_size_bytes: int | None = None,
    page_count: int | None = None,
    ocr_used: bool = False,
    extraction_quality_score: float | None = None,
    processing_status: str = "pending",
    error_message: str | None = None,
) -> Candidate:
    """Create a candidate record."""
    kwargs = dict(
        session_id=session_id,
        original_filename=original_filename,
        stored_file_path=stored_file_path,
        file_hash=file_hash,
        file_size_bytes=file_size_bytes,
        page_count=page_count,
        ocr_used=ocr_used,
        extraction_quality_score=extraction_quality_score,
        processing_status=processing_status,
        error_message=error_message,
    )
    if candidate_id:
        kwargs["id"] = candidate_id
    cand = Candidate(**kwargs)
    db.add(cand)
    db.commit()
    db.refresh(cand)
    return cand


def update_candidate_status(
    db: Session,
    candidate_id: str,
    processing_status: str,
    page_count: int | None = None,
    ocr_used: bool | None = None,
    extraction_quality_score: float | None = None,
    error_message: str | None = None,
) -> Candidate | None:
    """Update an existing candidate's extraction and processing status."""
    cand = db.get(Candidate, candidate_id)
    if not cand:
        return None
    cand.processing_status = processing_status
    if page_count is not None:
        cand.page_count = page_count
    if ocr_used is not None:
        cand.ocr_used = ocr_used
    if extraction_quality_score is not None:
        cand.extraction_quality_score = extraction_quality_score
    if error_message is not None:
        cand.error_message = error_message
    db.commit()
    db.refresh(cand)
    return cand


def create_resume_document(
    db: Session,
    candidate_id: str,
    raw_text: str,
    cleaned_text: str,
    sections_json: dict | None = None,
) -> ResumeDocument:
    """Store extracted resume text for a candidate."""
    doc = ResumeDocument(
        candidate_id=candidate_id,
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        sections_json=sections_json or {},
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def create_requirement_assessment(
    db: Session,
    candidate_id: str,
    requirement_id: str,
    status: str,
    evidence_snippet: str | None = None,
    source_page: int | None = None,
    source_section: str | None = None,
    similarity_score: float | None = None,
    explanation: str | None = None,
) -> RequirementAssessment:
    """Record evaluation for one requirement against a candidate."""
    assessment = RequirementAssessment(
        candidate_id=candidate_id,
        requirement_id=requirement_id,
        status=status,
        evidence_snippet=evidence_snippet,
        source_page=source_page,
        source_section=source_section,
        similarity_score=similarity_score,
        explanation=explanation,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


def create_candidate_score(
    db: Session,
    candidate_id: str,
    is_score_available: bool,
    unavailable_reason: str | None = None,
    total_score: float | None = None,
    skills_score: float | None = None,
    experience_score: float | None = None,
    education_score: float | None = None,
    keyword_context_score: float | None = None,
    readability_structure_score: float | None = None,
) -> CandidateScore:
    """Record deterministic score calculation results."""
    score = CandidateScore(
        candidate_id=candidate_id,
        is_score_available=is_score_available,
        unavailable_reason=unavailable_reason,
        total_score=total_score,
        skills_score=skills_score,
        experience_score=experience_score,
        education_score=education_score,
        keyword_context_score=keyword_context_score,
        readability_structure_score=readability_structure_score,
    )
    db.add(score)
    db.commit()
    db.refresh(score)
    return score


def delete_screening_session(db: Session, session_id: str) -> bool:
    """Delete a screening session and all cascaded children."""
    session = get_screening_session(db, session_id)
    if not session:
        return False
    db.delete(session)
    db.commit()
    return True
