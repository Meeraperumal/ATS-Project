from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str = "dev-secret-change-me"
    database_url: str = "sqlite:///./skills_hire.db"
    openai_api_key: str = ""
    interview_token_hours: int = 72
    upload_dir: str = "uploads/audio"


settings = Settings()
