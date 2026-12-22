from pathlib import Path

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TruSight"
    public_port: int = 8000
    data_dir: Path = Path("./data")
    database_url: str | None = None
    face_camera_source: int | str = 0
    voice_window_seconds: int = 15
    pdf_max_size_bytes: int = Field(default=25 * 1024 * 1024, ge=1)
    gemini_api_key: str | None = None
    gemini_text_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_live_transcription_model: str = "gemini-3.5-transcribe-live"
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-20b"
    frontend_dist: Path = Path("../frontend/dist")

    @field_validator("face_camera_source", mode="before")
    @classmethod
    def parse_camera_source(cls, value: object) -> object:
        if isinstance(value, str) and value.strip().lstrip("-").isdigit():
            return int(value)
        return value

    @model_validator(mode="after")
    def derive_database_url(self) -> "Settings":
        self.data_dir = self.resolve_path(self.data_dir)
        if self.database_url is None:
            database_path = self.data_dir / "truesight.db"
            self.database_url = f"sqlite:///{database_path.as_posix()}"
        return self

    @staticmethod
    def resolve_path(path: Path) -> Path:
        return path.expanduser() if path.is_absolute() else (PROJECT_ROOT / path).resolve()

    def ensure_data_dir(self) -> Path:
        path = self.resolve_path(self.data_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
