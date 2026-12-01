"""Pydantic request schemas for validating incoming API JSON payloads."""

from pydantic import BaseModel, Field, field_validator


class JobDescriptionCreateRequest(BaseModel):
    """Request body for submitting a job description."""

    title: str | None = Field(
        default=None,
        max_length=150,
        description="Optional job title, e.g., Python Backend Engineer.",
    )
    raw_text: str = Field(
        ...,
        min_length=20,
        description="Full job description text (minimum 20 characters).",
    )

    @field_validator("raw_text")
    @classmethod
    def raw_text_must_not_be_blank(cls, value: str) -> str:
        """Ensure whitespace-only job descriptions are rejected."""
        cleaned = value.strip()
        if len(cleaned) < 20:
            raise ValueError("Job description must contain at least 20 non-whitespace characters.")
        return cleaned
