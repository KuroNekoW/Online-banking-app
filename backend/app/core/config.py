from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://banking_app:change-me-in-local-env@localhost:5432/banking"
    app_name: str = "Mobile Banking API"
    jwt_secret_key: str = "development-only-change-this-secret-before-deployment"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    max_failed_login_attempts: int = 5
    otp_expiry_minutes: int = 5
    otp_max_attempts: int = 5
    otp_resend_cooldown_seconds: int = 30
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    email_from: str = "no-reply@banking.local"
    app_env: str = "development"
    seed_admin_email: str = "admin@banking.local"
    seed_admin_password: str = "ChangeThisAdminPassword123!"
    seed_demo_data: bool = False
    seed_demo_password: str = "DemoCustomer123!"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
