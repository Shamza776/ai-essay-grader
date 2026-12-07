from sqlalchemy import Boolean, Column, Integer, String, Text, ForeignKey, DateTime, JSON, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Essay(Base):
    __tablename__ = "essays"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # File info
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)  # Where the file is stored
    file_size = Column(Integer)  # In bytes
    
    # Extracted text (after OCR)
    extracted_text = Column(Text)
    
    # Status tracking
    status = Column(String, default="uploaded")  # uploaded, processing, graded, failed
    error_message = Column(Text, nullable=True)
    
    # Grading results
    total_score = Column(Float, nullable=True)
    criteria_scores = Column(JSON, nullable=True)  # Store scores per criterion
    feedback = Column(Text, nullable=True)
    processing_time = Column(Float, nullable=True) #time in seconds

    # Fairness and teacher review
    grading_mode = Column(String, nullable=True)        # scheme, ai or hybrid
    grading_details = Column(JSON, nullable=True)       # AI passes, scheme result, original proposal
    needs_review = Column(Boolean, default=False)
    review_reasons = Column(JSON, nullable=True)        # why it was flagged
    reviewed_at = Column(DateTime(timezone=True), nullable=True)  # set when the teacher approves
    teacher_comment = Column(Text, nullable=True)
    
    # Foreign keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    rubric_id = Column(Integer, ForeignKey("rubrics.id"), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="essays")
    rubric = relationship("Rubric", back_populates="essays")
    
    # Timestamps
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    graded_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())