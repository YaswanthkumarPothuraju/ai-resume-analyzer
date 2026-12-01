"""Bulk screening loop orchestrator isolating failed files and processing candidates."""

from sqlalchemy.orm import Session

from app.db import crud
from app.services.chunker import ResumeChunker
from app.services.gemini_client import GeminiClient
from app.services.jd_parser import JobDescriptionParser
from app.services.pdf_extractor import PDFExtractor
from app.services.rag_pipeline import RAGPipeline
from app.services.scoring import ATSScoringEngine
from app.services.text_cleaner import ResumeTextCleaner
from app.services.vector_store import VectorStoreService


class BulkScreener:
    """Processes batches of 10-20 resumes independently against one Job Description."""

    @classmethod
    def process_candidate_resume(
        cls,
        db: Session,
        session_id: str,
        candidate_id: str,
        filename: str,
        pdf_bytes: bytes,
        requirements: list[dict],
        gemini_client: GeminiClient | None = None,
    ) -> dict:
        """Process a single candidate with robust failure isolation."""
        try:
            # 1. PDF extraction + page OCR fallback
            extraction = PDFExtractor.extract_from_bytes(pdf_bytes)

            # 2. NLP cleaning & section detection
            cleaned_res = ResumeTextCleaner.process(extraction.raw_text)

            # 3. Save resume document in DB
            crud.create_resume_document(
                db=db,
                candidate_id=candidate_id,
                raw_text=cleaned_res.raw_text,
                cleaned_text=cleaned_res.cleaned_text,
                sections_json=cleaned_res.sections,
            )

            # Check if extraction yielded sufficient readable text
            if len(cleaned_res.cleaned_text) < 50:
                crud.update_candidate_status(
                    db=db,
                    candidate_id=candidate_id,
                    page_count=extraction.page_count,
                    ocr_used=extraction.ocr_used_any,
                    extraction_quality_score=extraction.average_quality_score,
                    processing_status="insufficient_evidence",
                    error_message="Insufficient readable text extracted from document.",
                )
                return {
                    "candidate_id": candidate_id,
                    "filename": filename,
                    "processing_status": "insufficient_evidence",
                    "reason": "Insufficient evidence — document text unreadable or empty.",
                }

            # 4. Chunking
            chunks = ResumeChunker.chunk_by_sections(cleaned_res.sections, candidate_id)

            # 5. Store embeddings in ChromaDB
            VectorStoreService.store_candidate_chunks(session_id, candidate_id, chunks)

            # 6. Requirement-level RAG evaluation
            assessments = RAGPipeline.evaluate_candidate_requirements(
                session_id=session_id,
                candidate_id=candidate_id,
                requirements=requirements,
                cleaned_resume_text=cleaned_res.cleaned_text,
                llm_client=gemini_client,
            )

            # Record assessments in DB
            for a in assessments:
                crud.create_requirement_assessment(
                    db=db,
                    candidate_id=candidate_id,
                    requirement_id=a["requirement_id"],
                    status=a["status"],
                    evidence_snippet=a["evidence_snippet"],
                    source_page=a["source_page"],
                    source_section=a["source_section"],
                    similarity_score=a["similarity_score"],
                    explanation=a["explanation"],
                )

            # 7. Deterministic Python ATS scoring
            score_res = ATSScoringEngine.calculate_score(
                assessments=assessments,
                extraction_quality=extraction.average_quality_score,
            )

            crud.create_candidate_score(
                db=db,
                candidate_id=candidate_id,
                is_score_available=score_res.is_score_available,
                unavailable_reason=score_res.unavailable_reason,
                total_score=score_res.total_score,
                skills_score=score_res.skills_score,
                experience_score=score_res.experience_score,
                education_score=score_res.education_score,
                keyword_context_score=score_res.keyword_context_score,
                readability_structure_score=score_res.readability_structure_score,
            )

            final_status = "scored" if score_res.is_score_available else "insufficient_evidence"
            crud.update_candidate_status(
                db=db,
                candidate_id=candidate_id,
                processing_status=final_status,
                page_count=extraction.page_count,
                ocr_used=extraction.ocr_used_any,
                extraction_quality_score=extraction.average_quality_score,
            )

            # Generate summaries for the report
            found_skills = [a["requirement_text"] for a in assessments if a["status"] == "Found" and a["category"] == "skill"]
            missing_skills = [a["requirement_text"] for a in assessments if a["status"] == "Not evidenced" and a["category"] == "skill"]

            return {
                "candidate_id": candidate_id,
                "filename": filename,
                "processing_status": final_status,
                "ocr_used": extraction.ocr_used_any,
                "page_count": extraction.page_count,
                "score": {
                    "is_score_available": score_res.is_score_available,
                    "unavailable_reason": score_res.unavailable_reason,
                    "label": "Project-defined compatibility estimate (not a universal ATS score)",
                    "total_score": score_res.total_score,
                    "categories": score_res.categories,
                },
                "highlights": {
                    "skills_summary": f"Found: {', '.join(found_skills) or 'None'}. Missing: {', '.join(missing_skills) or 'None'}.",
                    "experience_summary": "Experience evaluated against stated role tenure.",
                    "education_summary": "Academic requirements checked against credentials.",
                },
                "assessments": [
                    {
                        "requirement": a["requirement_text"],
                        "category": a["category"],
                        "priority": a["priority"],
                        "status": a["status"],
                        "source_page": a["source_page"],
                        "source_section": a["source_section"],
                        "evidence_snippet": a["evidence_snippet"],
                        "explanation": a["explanation"],
                    }
                    for a in assessments
                ],
                "improvement_suggestions": [
                    f"Consider explicitly evidencing '{req}' in your resume." for req in missing_skills[:3]
                ],
            }

        except Exception as e:
            # One failed file never stops the rest of the batch
            return {
                "candidate_id": candidate_id,
                "filename": filename,
                "processing_status": "extraction_error",
                "reason": f"Extraction error: {str(e)}",
            }
