from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./essays.db"
    
    # Security
    # Set SECRET_KEY in the environment for any real deployment. If unset, a
    # random key is generated at startup and logins reset on every restart.
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Comma-separated list of frontend origins allowed to call the API
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # File upload
    MAX_FILE_SIZE: int = 10485760  # 10MB
    UPLOAD_DIR: str = "./uploads"
    ALLOWED_EXTENSIONS: str = ".pdf,.jpg,.jpeg,.png"
    
    # Models
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    FEEDBACK_MODEL: str = "distilgpt2"
    
    class Config:
        env_file = ".env"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()

if not settings.SECRET_KEY:
    import secrets
    import warnings

    warnings.warn("SECRET_KEY is not set; using a random key for this run only.")
    settings.SECRET_KEY = secrets.token_urlsafe(32)