"""Google Gemini client adapter (BYOK, temporary in-memory use only, zero persistence)."""

import json
from google import genai
from google.genai import types

from app.schemas.llm_outputs import ParsedJobDescriptionOutput, RequirementEvaluationOutput
from app.services.llm_base import LLMClient


class GeminiClient(LLMClient):
    """Gemini client adapter utilizing user-supplied API key."""

    DEFAULT_MODEL = "gemini-2.5-flash"

    def __init__(self, api_key: str):
        if not api_key or not api_key.strip():
            raise ValueError("A valid Gemini API key must be provided.")
        self.api_key = api_key.strip()
        self.client = genai.Client(api_key=self.api_key)

    def parse_job_description(self, raw_jd: str) -> ParsedJobDescriptionOutput:
        """Extract structured requirements from JD using structured output."""
        prompt = (
            "You are an expert HR recruitment parser. Analyze the following Job Description "
            "and extract granular, explicit requirements categorized into skills, experience, education, "
            "and keywords. Classify each as 'required' or 'preferred'.\n\n"
            f"--- JOB DESCRIPTION ---\n{raw_jd}\n--- END JOB DESCRIPTION ---"
        )

        response = self.client.models.generate_content(
            model=self.DEFAULT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ParsedJobDescriptionOutput,
                temperature=0.1,
            ),
        )

        try:
            data = json.loads(response.text)
            return ParsedJobDescriptionOutput.model_validate(data)
        except Exception:
            # Fallback if parsing fails
            return ParsedJobDescriptionOutput(
                title="Extracted Position",
                requirements=[],
            )

    def evaluate_requirement(
        self,
        requirement_text: str,
        category: str,
        priority: str,
        retrieved_evidence_chunks: list[str],
    ) -> RequirementEvaluationOutput:
        """Assess requirement evidence grounded strictly in retrieved chunks (no hallucination)."""
        evidence_context = "\n\n".join(
            [f"[Chunk {idx+1}]\n{chunk}" for idx, chunk in enumerate(retrieved_evidence_chunks)]
        )

        prompt = (
            "You are an evidence verification engine. Evaluate whether the supplied resume chunks provide "
            "truthful, verifiable evidence for the specific job requirement. "
            "STRICT RULES:\n"
            "1. Ground your decision SOLELY on the supplied resume chunks.\n"
            "2. If evidence is clear and explicit, choose 'Found' and quote the exact sentence.\n"
            "3. If evidence is ambiguous or indirect, choose 'Needs verification'.\n"
            "4. If no supporting text is present, choose 'Not evidenced'. DO NOT INVENT SKILLS.\n"
            "5. If text is unreadable or truncated, choose 'Insufficient evidence'.\n\n"
            f"REQUIREMENT ({category}, {priority}): {requirement_text}\n\n"
            f"--- CANDIDATE RESUME EVIDENCE CHUNKS ---\n{evidence_context}\n--- END RESUME CHUNKS ---"
        )

        response = self.client.models.generate_content(
            model=self.DEFAULT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RequirementEvaluationOutput,
                temperature=0.0,
            ),
        )

        try:
            data = json.loads(response.text)
            return RequirementEvaluationOutput.model_validate(data)
        except Exception:
            return RequirementEvaluationOutput(
                status="Not evidenced",
                evidence_snippet=None,
                explanation="Failed to parse LLM evaluation response.",
            )
