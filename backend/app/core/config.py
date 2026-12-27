"""Application configuration loaded from environment variables.

Uses pydantic-settings to validate and type-check settings on startup.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable mapping."""

    # Application environment
    environment: str = Field(
        default="development",
        description="Deployment environment",
    )
    host: str = Field(default="0.0.0.0", description="Host to bind the server")
    port: int = Field(default=8000, description="Port to bind the server")
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="json",
        description="Structured logging format: json or text",
    )

    # Security & CORS
    cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:3000",
        description="Comma-separated allowed frontend origins",
    )

    # Database
    database_url: str = Field(
        default="postgresql://agrivision_user:example_password@localhost/agrivision",
        description="Neon PostgreSQL connection URL",
    )
    db_pool_size: int = Field(
        default=5,
        description="Database connection pool size",
    )
    db_max_overflow: int = Field(
        default=10,
        description="Database connection pool max overflow",
    )
    db_pool_timeout: int = Field(
        default=30,
        description="Database connection pool timeout in seconds",
    )
    db_pool_recycle: int = Field(
        default=1800,
        description="Connection recycle interval in seconds to purge stale sockets",
    )
    db_pool_pre_ping: bool = Field(
        default=True,
        description="Validate connection liveness via SELECT 1 before checkout",
    )
    data_retention_days: int = Field(
        default=90,
        description="Maximum days to retain historical prediction metadata",
    )

    # ML Inference
    model_path: str = Field(
        default="ml/models/agrivision_mobilenetv2.onnx",
        description="Path to ONNX model file",
    )
    expected_model_checksum: str | None = Field(
        default="acf09345d6ffc58a57aaac0f0cb2a783ecb76efcac1d7f2f3be5e973cacc594f",
        description="Expected SHA-256 checksum of the ONNX model file for integrity",
    )

    confidence_threshold: float = Field(
        default=0.70,
        description="Minimum confidence for accepting predictions",
    )
    max_image_size_mb: int = Field(
        default=5,
        description="Maximum allowed image upload size in MB",
    )

    # Frontend
    vite_api_url: str = Field(
        default="http://localhost:8000",
        description="API URL for frontend",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def max_image_size_bytes(self) -> int:
        """Maximum image size in bytes."""
        return self.max_image_size_mb * 1024 * 1024


settings = Settings()
