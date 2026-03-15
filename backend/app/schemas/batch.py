from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class BatchJob(BaseModel):
    id: int
    essay_ids: List[int]
    rubric_id: int
    status: str  # pending, processing, completed, failed
    created_at: datetime
    completed_at: Optional[datetime] = None
    results: Optional[List[dict]] = None
    
    class Config:
        from_attributes = True

class BatchCreate(BaseModel):
    essay_ids: List[int]
    rubric_id: int

class BatchStatus(BaseModel):
    job_id: int
    status: str
    progress: int  # percentage
    completed: int
    total: int