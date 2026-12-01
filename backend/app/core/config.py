"""Application configuration loaded from environment variables (.env)."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Typed application settings with safe development defaults."""

    app_name: str = "AI Resume Analyzer & HR Bulk Screening System"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    database_url: str = "postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/resume_analyzer_db"
    chroma_persist_dir: str = "./data/chroma"
    temp_upload_dir: str = "./data/uploads"
    max_file_size_mb: int = 10
    max_bulk_resumes: int = 20
    tesseract_cmd: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
