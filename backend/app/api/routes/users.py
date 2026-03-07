from fastapi import APIRouter, Depends
from app.api.dependencies import get_current_active_user
from app.schemas.user import User

router = APIRouter()

@router.get("/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Get current logged in user"""
    return current_user