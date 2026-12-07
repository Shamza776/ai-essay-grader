from pydantic import BaseModel, ConfigDict, Field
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
    rubric_id: Optional[int] = None
    grading_mode: Optional[str] = None
    needs_review: Optional[bool] = None
    reviewed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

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
    error_message: Optional[str] = None
    extracted_text: Optional[str] = None
    grading_mode: Optional[str] = None
    grading_details: Optional[Dict[str, Any]] = None
    needs_review: Optional[bool] = None
    review_reasons: Optional[List[str]] = None
    reviewed_at: Optional[datetime] = None
    teacher_comment: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CriterionOverride(BaseModel):
    criterion: str
    score: float = Field(ge=0)


class EssayReview(BaseModel):
    """Teacher's decision on a graded essay."""
    criteria_scores: Optional[List[CriterionOverride]] = None  # omit to accept the proposed scores
    feedback: Optional[str] = None
    teacher_comment: Optional[str] = None
    approve: bool = True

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