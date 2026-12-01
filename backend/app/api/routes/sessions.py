"""Screening session retrieval and cascade deletion endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import crud
from app.db.database import get_db
from app.db.models import Candidate, ScreeningSession
from app.services.vector_store import VectorStoreService

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.get("/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db)):
    """Retrieve full screening session details and candidates."""
    session = crud.get_screening_session(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found.",
        )

    candidates = db.execute(
        select(Candidate).where(Candidate.session_id == session_id)
    ).scalars().all()

    return {
        "session_id": session.id,
        "mode": session.mode,
        "status": session.status,
        "created_at": session.created_at,
        "candidate_count": len(candidates),
        "candidates": [
            {
                "id": c.id,
                "filename": c.original_filename,
                "status": c.processing_status,
                "ocr_used": c.ocr_used,
            }
            for c in candidates
        ],
    }


@router.delete("/{session_id}")
def delete_session(session_id: str, db: Session = Depends(get_db)):
    """Cascade delete session records from PostgreSQL, ChromaDB, and disk storage."""
    session = crud.get_screening_session(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found.",
        )

    # 1. Purge vectors from ChromaDB
    VectorStoreService.delete_session_vectors(session_id)

    # 2. Delete from PostgreSQL (cascades to all children tables)
    crud.delete_screening_session(db, session_id)

    return {
        "status": "deleted",
        "session_id": session_id,
        "message": "Screening session, database records, and ChromaDB vectors successfully purged.",
    }
