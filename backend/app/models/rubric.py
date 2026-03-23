from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Rubric(Base):
    __tablename__ = "rubrics"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)  # e.g., "Marketing Midterm Rubric"
    description = Column(Text, nullable=True)
    
    # The actual rubric criteria stored as JSON
    # Example: [{"criterion": "Understanding", "max_score": 30}, ...]
    criteria = Column(JSON, nullable=False)
    
    # Model answer text (optional)
    model_answer = Column(Text, nullable=True)

    grading_mode = Column(String, default="ai")  # "ai" or "model_answer"
    
    # Who created it
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="rubrics")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

     # Relationships
    user = relationship("User", back_populates="rubrics")
    essays = relationship("Essay", back_populates="rubric") 
    