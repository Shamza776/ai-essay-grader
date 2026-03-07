from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

# Base essay properties
class EssayBase(BaseModel):
    filename: str
    rubric_id: int

# Response when uploading
class EssayUploadResponse(BaseModel):
    id: int
    filename: str
    status: str
    message: str = "Essay uploaded successfully"

# Essay status response
class EssayStatus(BaseModel):
    id: int
    filename: str
    status: str
    uploaded_at: datetime
    graded_at: Optional[datetime] = None
    total_score: Optional[float] = None

# Full essay response (including results)
class EssayResponse(EssayBase):
    id: int
    file_path: str
    file_size: Optional[int]
    status: str
    total_score: Optional[float]
    criteria_scores: Optional[List[Dict[str, Any]]]
    feedback: Optional[str]
    user_id: int
    uploaded_at: datetime
    graded_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Grading request
class GradeRequest(BaseModel):
    essay_id: int
    rubric_id: int

# Grading response
class GradeResponse(BaseModel):
    essay_id: int
    total_score: float
    criteria_scores: List[Dict[str, Any]]
    feedback: str