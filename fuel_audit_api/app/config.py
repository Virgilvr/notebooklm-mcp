from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/fuel_audit"

    # CORS — restringir en producción (ej: "https://myapp.com,https://admin.myapp.com")
    cors_origins: list[str] = ["*"]

    # Límite de tamaño de archivo CSV en bytes (default: 10 MB)
    max_upload_bytes: int = 10 * 1024 * 1024

    allowed_hour_start: int = 6
    allowed_hour_end: int = 20

    min_liters: float = 1.0
    max_liters: float = 500.0

    @field_validator("allowed_hour_start", "allowed_hour_end")
    @classmethod
    def hours_in_range(cls, v: int) -> int:
        if not (0 <= v <= 23):
            raise ValueError("Las horas deben estar entre 0 y 23")
        return v

    @model_validator(mode="after")
    def validate_ranges(self) -> "Settings":
        if self.allowed_hour_start >= self.allowed_hour_end:
            raise ValueError("allowed_hour_start debe ser menor que allowed_hour_end")
        if self.min_liters >= self.max_liters:
            raise ValueError("min_liters debe ser menor que max_liters")
        return self


settings = Settings()
