"""Complete integration and unit test suite for AI Resume Analyzer."""

import io
import sys
from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use SQLite for testing
import os
os.environ["DATABASE_URL"] = "sqlite:///./test_app.db"
os.environ["APP_ENV"] = "testing"

from app.db.database import Base, engine
from app.main import app
from app.services.chunker import ResumeChunker
from app.services.scoring import ATSScoringEngine
from app.services.text_cleaner import ResumeTextCleaner

Base.metadata.create_all(bind=engine)
client = TestClient(app)


def create_sample_pdf(text: str) -> bytes:
    """Helper to generate an in-memory PDF byte stream for testing."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), text)
    pdf_bytes = doc.write()
    doc.close()
    return pdf_bytes


def test_health_check():
    """Verify health endpoint."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_text_cleaning_and_section_detection():
    """Verify NLP cleaner preserves tech keywords and identifies sections."""
    raw = (
        "SKILLS\n"
        "Python, FastAPI, C++, PostgreSQL, Docker\n\n"
        "EXPERIENCE\n"
        "Backend Developer with 3+ years building REST APIs.\n\n"
        "EDUCATION\n"
        "B.Tech in Computer Science\n"
    )
    result = ResumeTextCleaner.process(raw)
    assert "C++" in result.cleaned_text
    assert "Python" in result.sections["skills"]
    assert "Backend Developer" in result.sections["experience"]
    assert "Computer Science" in result.sections["education"]


def test_chunker():
    """Verify section-aware chunker tags sections accurately."""
    sections = {
        "skills": "Python, FastAPI, PostgreSQL",
        "experience": "Senior Backend Engineer at Acme Corp.",
    }
    chunks = ResumeChunker.chunk_by_sections(sections, candidate_id="cand_123")
    assert len(chunks) == 2
    assert chunks[0].section in ["skills", "experience"]


def test_ats_scoring_arithmetic():
    """Verify Python deterministic ATS scoring engine weights."""
    assessments = [
        {"category": "skill", "status": "Found"},
        {"category": "skill", "status": "Found"},
        {"category": "experience", "status": "Found"},
        {"category": "education", "status": "Found"},
        {"category": "keyword", "status": "Needs verification"},
    ]
    res = ATSScoringEngine.calculate_score(assessments, extraction_quality=1.0)
    assert res.is_score_available is True
    assert res.total_score is not None
    assert res.total_score > 70.0
    assert len(res.categories) == 5


def test_individual_analysis_endpoint():
    """Test full /api/v1/analyze flow with generated PDF."""
    resume_text = (
        "Jane Doe\n"
        "jane@example.com\n\n"
        "SKILLS\n"
        "Python, FastAPI, PostgreSQL, Docker, Git\n\n"
        "EXPERIENCE\n"
        "Senior Python Backend Developer with 4 years experience building high-scale APIs.\n\n"
        "EDUCATION\n"
        "Bachelor of Science in Computer Science\n"
    )
    pdf_bytes = create_sample_pdf(resume_text)

    jd_text = (
        "Job Title: Python Developer\n"
        "Requirements:\n"
        "- 3+ years of Python and FastAPI experience\n"
        "- PostgreSQL database proficiency\n"
        "- Degree in Computer Science or related field\n"
    )

    response = client.post(
        "/api/v1/analyze",
        data={"provider": "gemini", "job_description": jd_text},
        files={"resume_file": ("jane_resume.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["filename"] == "jane_resume.pdf"
    assert data["processing_status"] == "scored"
    assert data["score"]["is_score_available"] is True
    assert data["score"]["total_score"] > 60.0
    assert len(data["assessments"]) > 0


def test_session_cleanup():
    """Verify safe cascade deletion of session."""
    # First create a session via analyze
    pdf_bytes = create_sample_pdf("Skills: Python, FastAPI\nExperience: 2 years")
    res = client.post(
        "/api/v1/analyze",
        data={"provider": "gemini", "job_description": "Need Python developer with FastAPI"},
        files={"resume_file": ("test.pdf", pdf_bytes, "application/pdf")},
    )
    session_id = res.json()["session_id"]

    # Delete session
    del_res = client.delete(f"/api/v1/sessions/{session_id}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Confirm 404
    get_res = client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 404
