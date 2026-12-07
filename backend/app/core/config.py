from pydantic_settings import BaseSettings, SettingsConfigDict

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
    
    # AI grading (any OpenAI-compatible API; defaults to Groq)
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.groq.com/openai/v1"
    LLM_MODEL: str = "openai/gpt-oss-120b"
    LLM_FALLBACK_MODEL: str = ""  # tried when the main model is overloaded or rate-limited
    LLM_TIMEOUT_SECONDS: float = 60
    AI_PASSES: int = 3            # independent grading passes per essay
    AI_PASS_CONCURRENCY: int = 1  # passes run at once; keep low on free tiers with per-minute limits
    AI_TEMPERATURE: float = 0.5   # some variation so passes can reveal uncertainty
    # Flag a criterion for review when scores differ by more than this share of its max
    DISAGREEMENT_THRESHOLD: float = 0.2
    # Cap AI-graded essays per user per 24h so a public demo can't exhaust the API quota (0 = no cap)
    AI_DAILY_LIMIT_PER_USER: int = 30
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()

if not settings.SECRET_KEY:
    import secrets
    import warnings

    warnings.warn("SECRET_KEY is not set; using a random key for this run only.")
    settings.SECRET_KEY = secrets.token_urlsafe(32)