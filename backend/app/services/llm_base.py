"""Provider-independent LLM client interface."""

from abc import ABC, abstractmethod
from app.schemas.llm_outputs import ParsedJobDescriptionOutput, RequirementEvaluationOutput


class LLMClient(ABC):
    """Abstract interface for LLM provider adapters (Gemini, OpenAI, etc.)."""

    @abstractmethod
    def parse_job_description(self, raw_jd: str) -> ParsedJobDescriptionOutput:
        """Parse raw job description into structured requirements."""
        pass

    @abstractmethod
    def evaluate_requirement(
        self,
        requirement_text: str,
        category: str,
        priority: str,
        retrieved_evidence_chunks: list[str],
    ) -> RequirementEvaluationOutput:
        """Evaluate evidence for one requirement using grounded LLM interpretation."""
        pass
