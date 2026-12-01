"""Pydantic schemas for structured LLM parsing and evaluation outputs."""

from typing import Literal
from pydantic import BaseModel, Field


class ParsedRequirementItem(BaseModel):
    """Single structured requirement extracted from a Job Description."""
    category: Literal["skill", "experience", "education", "keyword"] = Field(
        ..., description="Requirement category"
    )
    priority: Literal["required", "preferred"] = Field(
        ..., description="Whether requirement is required or nice-to-have"
    )
    requirement_text: str = Field(..., description="Clean, explicit requirement statement")
    normalized_key: str = Field(..., description="Short normalized identifier, e.g. python, fastapi")


class ParsedJobDescriptionOutput(BaseModel):
    """Full structured output schema for Job Description parsing."""
    title: str = Field(default="Position", description="Inferred or stated job title")
    requirements: list[ParsedRequirementItem] = Field(
        default_factory=list, description="List of granular job requirements"
    )


class RequirementEvaluationOutput(BaseModel):
    """Structured assessment output for one candidate requirement."""
    status: Literal["Found", "Needs verification", "Not evidenced", "Insufficient evidence"] = Field(
        ..., description="Evidence verification status"
    )
    evidence_snippet: str | None = Field(
        default=None, description="Exact quotation from candidate resume text supporting the assessment"
    )
    source_page: int | None = Field(default=None, description="Page number of evidence")
    source_section: str | None = Field(default=None, description="Section of evidence")
    explanation: str = Field(
        ..., description="Objective explanation of the assessment grounded solely in supplied text"
    )
