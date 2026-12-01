"""SQLAlchemy ORM models for AI Resume Analyzer (7 normalized tables)."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.database import Base

# Compatibility type: use JSONB on PostgreSQL, JSON on SQLite
JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


def generate_uuid() -> str:
    """Generate a random UUID4 string for primary keys."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Get current timestamp in UTC timezone."""
    return datetime.now(timezone.utc)


class ScreeningSession(Base):
    """Represents an individual or bulk screening analysis session."""

    __tablename__ = "screening_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    mode: Mapped[str] = mapped_column(String(20), default="individual")  # individual or bulk
    llm_provider: Mapped[str] = mapped_column(String(50), default="gemini")
    status: Mapped[str] = mapped_column(String(50), default="processing")  # processing, completed, error
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    job_description: Mapped["JobDescription"] = relationship(
        "JobDescription", back_populates="session", uselist=False, cascade="all, delete-orphan"
    )
    candidates: Mapped[list["Candidate"]] = relationship(
        "Candidate", back_populates="session", cascade="all, delete-orphan"
    )


class JobDescription(Base):
    """Stores the Job Description submitted for a screening session."""

    __tablename__ = "job_descriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("screening_sessions.id", ondelete="CASCADE"), unique=True, index=True
    )
    title: Mapped[str | None] = mapped_column(String(150), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text)
    parsed_summary: Mapped[dict | None] = mapped_column(JSON_TYPE, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    # Relationships
    session: Mapped["ScreeningSession"] = relationship("ScreeningSession", back_populates="job_description")
    requirements: Mapped[list["JobRequirement"]] = relationship(
        "JobRequirement", back_populates="job_description", cascade="all, delete-orphan"
    )


class JobRequirement(Base):
    """Individual parsed requirement extracted from a Job Description."""

    __tablename__ = "job_requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    job_description_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_descriptions.id", ondelete="CASCADE"), index=True
    )
    category: Mapped[str] = mapped_column(String(50))  # skill, experience, education, keyword
    priority: Mapped[str] = mapped_column(String(20), default="required")  # required or preferred
    requirement_text: Mapped[str] = mapped_column(Text)
    normalized_key: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Relationships
    job_description: Mapped["JobDescription"] = relationship("JobDescription", back_populates="requirements")
    assessments: Mapped[list["RequirementAssessment"]] = relationship(
        "RequirementAssessment", back_populates="requirement", cascade="all, delete-orphan"
    )


class Candidate(Base):
    """Represents an uploaded candidate resume within a session."""

    __tablename__ = "candidates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("screening_sessions.id", ondelete="CASCADE"), index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ocr_used: Mapped[bool] = mapped_column(Boolean, default=False)
    extraction_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(50), default="pending")  # pending, scored, insufficient_evidence, extraction_error
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    # Relationships
    session: Mapped["ScreeningSession"] = relationship("ScreeningSession", back_populates="candidates")
    resume_document: Mapped["ResumeDocument"] = relationship(
        "ResumeDocument", back_populates="candidate", uselist=False, cascade="all, delete-orphan"
    )
    assessments: Mapped[list["RequirementAssessment"]] = relationship(
        "RequirementAssessment", back_populates="candidate", cascade="all, delete-orphan"
    )
    score: Mapped["CandidateScore"] = relationship(
        "CandidateScore", back_populates="candidate", uselist=False, cascade="all, delete-orphan"
    )


class ResumeDocument(Base):
    """Stores extracted raw and cleaned text separated from candidate metadata."""

    __tablename__ = "resume_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("candidates.id", ondelete="CASCADE"), unique=True, index=True
    )
    raw_text: Mapped[str] = mapped_column(Text)
    cleaned_text: Mapped[str] = mapped_column(Text)
    sections_json: Mapped[dict | None] = mapped_column(JSON_TYPE, nullable=True)

    # Relationships
    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="resume_document")


class RequirementAssessment(Base):
    """Evaluation result for one candidate against one job requirement."""

    __tablename__ = "requirement_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("candidates.id", ondelete="CASCADE"), index=True
    )
    requirement_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_requirements.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(50))  # Found, Needs verification, Not evidenced, Extraction error, Insufficient evidence
    evidence_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_section: Mapped[str | None] = mapped_column(String(100), nullable=True)
    similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="assessments")
    requirement: Mapped["JobRequirement"] = relationship("JobRequirement", back_populates="assessments")


class CandidateScore(Base):
    """Deterministic Python-calculated compatibility score breakdown."""

    __tablename__ = "candidate_scores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("candidates.id", ondelete="CASCADE"), unique=True, index=True
    )
    is_score_available: Mapped[bool] = mapped_column(Boolean, default=True)
    unavailable_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    total_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    skills_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    experience_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    education_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    keyword_context_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    readability_structure_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    # Relationships
    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="score")
