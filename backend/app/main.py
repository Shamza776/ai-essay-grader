from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.routes import auth, users, essays, rubrics, batch
from app.api.routes import auth, users, rubrics, essays, batch, analytics

app = FastAPI(
    title="AI Essay Grader API",
    description="Grade essays automatically using transformer models",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
    return {"status": "healthy", "model": settings.EMBEDDING_MODEL}