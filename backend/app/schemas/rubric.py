from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

# Base rubric properties
class RubricBase(BaseModel):
    title: str
    description: Optional[str] = None
    criteria: List[Dict[str, Any]]
    model_answer: Optional[str] = None

# Create rubric request
class RubricCreate(RubricBase):
    pass

# Update rubric request
class RubricUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    criteria: Optional[List[Dict[str, Any]]] = None
    model_answer: Optional[str] = None

# Rubric response
class Rubric(RubricBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True