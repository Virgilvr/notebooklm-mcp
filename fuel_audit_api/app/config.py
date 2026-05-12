from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Sin default: la app falla en startup si DATABASE_URL no está definida.
    # Esto previene que credenciales de ejemplo lleguen a producción silenciosamente.
    database_url: str = Field(..., description="URL de conexión a PostgreSQL (obligatoria)")

    # CORS vacío por default = ningún origen externo permitido.
    # Debe configurarse explícitamente en cada entorno.
    cors_origins: list[str] = Field(
        default_factory=list,
        description="Lista de orígenes CORS autorizados. Vacío = solo same-origin.",
    )

    max_upload_bytes: int = Field(
        default=10 * 1024 * 1024,
        description="Tamaño máximo de archivo CSV en bytes",
    )

    allowed_hour_start: int = Field(default=6, ge=0, le=22)
    allowed_hour_end: int = Field(default=20, ge=1, le=23)

    min_liters: float = Field(default=1.0, gt=0)
    max_liters: float = Field(default=500.0, gt=0)

    @model_validator(mode="after")
    def validate_ranges(self) -> "Settings":
        if self.allowed_hour_start >= self.allowed_hour_end:
            raise ValueError(
                f"allowed_hour_start ({self.allowed_hour_start}) debe ser "
                f"menor que allowed_hour_end ({self.allowed_hour_end})"
            )
        if self.min_liters >= self.max_liters:
            raise ValueError(
                f"min_liters ({self.min_liters}) debe ser menor que max_liters ({self.max_liters})"
            )
        return self


settings = Settings()
