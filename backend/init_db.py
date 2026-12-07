"""Create all database tables. The API also does this on startup."""
from app.core.database import Base, engine
from app.models import user, rubric, essay, batch  # noqa: F401

print("Creating database tables...")
Base.metadata.create_all(bind=engine)
print("Done!")
