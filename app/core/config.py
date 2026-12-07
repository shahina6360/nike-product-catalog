from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Product Catalog API"
    database_url: str = "postgresql+psycopg://catalog:catalog@localhost:5432/catalog"
    redis_url: str | None = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 60
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
