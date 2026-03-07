from pydantic import BaseModel
from typing import Optional

class Token(BaseModel):
    """Token response schema"""
    access_token: str
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    """Contents of JWT token"""
    sub: Optional[str] = None  # Subject (user id)
    exp: Optional[int] = None  # Expiration