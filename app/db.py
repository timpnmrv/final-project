from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_password: str
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    calendar_base_url: str


settings = Settings()
url = URL.create(
    "postgresql+asyncpg", username="booking", password=settings.postgres_password,
    host=settings.postgres_host, port=settings.postgres_port, database="booking"
)
engine = create_async_engine(url)
Session = async_sessionmaker(engine)
