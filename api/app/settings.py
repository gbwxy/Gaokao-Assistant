from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://gaokao:gaokao@localhost:5432/gaokao"
    redis_url: str = "redis://localhost:6379/0"
    api_secret: str = "local-dev-secret"


settings = Settings()
