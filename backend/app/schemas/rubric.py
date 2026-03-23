from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class RubricBase(BaseModel):
    title: str
    description: Optional[str] = None
    criteria: List[Dict[str, Any]]
    model_answer: Optional[str] = None
    grading_mode: Optional[str] = Field(default="ai")

class RubricCreate(RubricBase):
    pass

class RubricUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    criteria: Optional[List[Dict[str, Any]]] = None
    model_answer: Optional[str] = None
    grading_mode: Optional[str] = None

class Rubric(RubricBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True