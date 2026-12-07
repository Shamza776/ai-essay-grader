from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

def _normalise_url(url: str) -> str:
    # Some hosts hand out postgres://, which SQLAlchemy 2 no longer accepts
    return "postgresql://" + url[len("postgres://"):] if url.startswith("postgres://") else url


DATABASE_URL = _normalise_url(settings.DATABASE_URL)
_is_sqlite = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    pool_pre_ping=not _is_sqlite,  # serverless Postgres (Neon) drops idle connections
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()