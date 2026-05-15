from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # DB
    database_url: str = "postgresql+asyncpg://marketdx_user:marketdx_secret_2024@db:5432/marketdx"
    # Security
    secret_key: str = "change-this-in-production"
    access_token_expire_minutes: int = 1440
    algorithm: str = "HS256"
    # Admin
    admin_email: str = "admin@marketdx.com"
    admin_password: str = "Admin@123"
    # CORS
    cors_origins: List[str] = ["http://localhost", "http://localhost:80", "http://127.0.0.1"]
    # App
    app_env: str = "development"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
