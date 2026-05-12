from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/fuel_audit"
    sync_database_url: str = "postgresql://user:password@localhost:5432/fuel_audit"

    allowed_hour_start: int = 6
    allowed_hour_end: int = 20

    min_liters: float = 1.0
    max_liters: float = 500.0

    class Config:
        env_file = ".env"


settings = Settings()
