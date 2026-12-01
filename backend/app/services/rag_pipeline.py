"""Evidence-grounded RAG pipeline (Retrieve -> Validate -> Verify)."""

from app.schemas.llm_outputs import RequirementEvaluationOutput
from app.services.llm_base import LLMClient
from app.services.matcher import SkillMatcher
from app.services.vector_store import VectorStoreService


class RAGPipeline:
    """Orchestrates requirement-by-requirement retrieval and evidence verification."""

    @classmethod
    def evaluate_candidate_requirements(
        cls,
        session_id: str,
        candidate_id: str,
        requirements: list[dict],
        cleaned_resume_text: str,
        llm_client: LLMClient | None = None,
    ) -> list[dict]:
        """Process each requirement against the candidate's vector chunks."""
        evaluations: list[dict] = []

        for req in requirements:
            req_text = req.get("requirement_text", "")
            category = req.get("category", "skill")
            priority = req.get("priority", "required")
            req_id = req.get("id", "")

            # 1. Retrieve top-K relevant chunks from ChromaDB for this candidate
            retrieved = VectorStoreService.retrieve_relevant_chunks(
                session_id=session_id,
                candidate_id=candidate_id,
                query=req_text,
                top_k=3,
            )

            chunk_texts = [r["text"] for r in retrieved]
            top_similarity = retrieved[0]["similarity"] if retrieved else 0.0
            top_meta = retrieved[0]["metadata"] if retrieved else {}

            status = "Not evidenced"
            evidence_snippet = None
            explanation = "No explicit evidence found in the extracted resume."

            # 2. Check deterministic exact/alias and keyword-token match first
            exact_found, token_ratio, matched_terms = SkillMatcher.match_requirement(
                req_text, cleaned_resume_text, category=category
            )

            # 3. Use LLM verification if available and chunks retrieved
            if llm_client and chunk_texts:
                try:
                    llm_eval: RequirementEvaluationOutput = llm_client.evaluate_requirement(
                        requirement_text=req_text,
                        category=category,
                        priority=priority,
                        retrieved_evidence_chunks=chunk_texts,
                    )
                    status = llm_eval.status
                    evidence_snippet = llm_eval.evidence_snippet
                    explanation = llm_eval.explanation
                except Exception:
                    # Fallback if LLM call fails
                    if exact_found or top_similarity > 0.65:
                        status = "Found" if (exact_found or top_similarity > 0.75) else "Needs verification"
                        evidence_snippet = chunk_texts[0][:200] if chunk_texts else None
                        explanation = f"Matched via retrieval/keywords (similarity: {top_similarity:.2f})."
            else:
                # Heuristic deterministic evaluation when running without live LLM
                if exact_found:
                    status = "Found"
                    evidence_snippet = chunk_texts[0][:200] if chunk_texts else f"Matched keywords: {', '.join(matched_terms)}"
                    explanation = f"Explicit requirement evidence matched ({', '.join(matched_terms)})."
                elif token_ratio > 0 or top_similarity > 0.70:
                    if top_similarity > 0.70:
                        status = "Found"
                        explanation = f"Semantic match found (similarity: {top_similarity:.2f})."
                    else:
                        status = "Needs verification"
                        explanation = f"Partial keyword match ({', '.join(matched_terms) or 'semantic'})."
                    evidence_snippet = chunk_texts[0][:200] if chunk_texts else None
                elif top_similarity > 0.50:
                    status = "Needs verification"
                    evidence_snippet = chunk_texts[0][:200] if chunk_texts else None
                    explanation = f"Partial semantic similarity ({top_similarity:.2f})."

            evaluations.append({
                "requirement_id": req_id,
                "requirement_text": req_text,
                "category": category,
                "priority": priority,
                "status": status,
                "evidence_snippet": evidence_snippet,
                "source_page": top_meta.get("page_number", 1),
                "source_section": top_meta.get("section", "Experience"),
                "similarity_score": top_similarity,
                "explanation": explanation,
            })

        return evaluations
