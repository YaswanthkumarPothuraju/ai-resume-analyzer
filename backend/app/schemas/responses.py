"""Pydantic response schemas for API endpoints."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response returned by GET /api/v1/health."""

    status: str
    app_name: str
    environment: str


class PlaceholderResponse(BaseModel):
    """Standard placeholder response for unimplemented routes."""

    status: str
    endpoint: str
    message: str


class ResumeUploadResponse(BaseModel):
    """Response returned by the resume upload placeholder endpoint."""

    status: str
    filename: str
    content_type: str | None
    size_bytes: int
    message: str


class JobDescriptionResponse(BaseModel):
    """Response returned by the JD submission placeholder endpoint."""

    status: str
    title: str | None
    character_count: int
    message: str
