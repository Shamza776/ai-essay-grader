from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine
from app.api.routes import auth, users, rubrics, essays, batch, analytics
# Import every model so create_all knows about all tables
from app.models import user, rubric, essay, batch as batch_model  # noqa: F401

# Create any missing tables on startup (safe to run repeatedly)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Essay Grader API",
    description="Grade essays against a teacher's rubric with a marking scheme, an AI model, or both",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,  # Cache preflight requests for 1 hour
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(essays.router, prefix="/api/essays", tags=["essays"])
app.include_router(rubrics.router, prefix="/api/rubrics", tags=["rubrics"])
app.include_router(batch.router, prefix="/api/batch", tags=["batch"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"]) 

@app.get("/")
def root():
    return {"message": "Welcome to AI Essay Grader API"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "ai_enabled": bool(settings.LLM_API_KEY), "model": settings.LLM_MODEL}