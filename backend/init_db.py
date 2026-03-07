# init_db.py
from app.core.database import engine, Base
from app.models import user  # This imports the model so SQLAlchemy knows about it

print("Creating database tables...")
Base.metadata.create_all(bind=engine)
print("Done!")