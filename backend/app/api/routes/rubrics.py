from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.api import dependencies
from app.models.user import User
from app.models.rubric import Rubric
from app.schemas.rubric import RubricCreate, RubricUpdate, Rubric as RubricSchema

router = APIRouter()

@router.post("/", response_model=RubricSchema)
def create_rubric(
    rubric_data: RubricCreate,  # Make sure this includes grading_mode
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Create a new grading rubric"""
    
    # Set default mode if not provided
    rubric_dict = rubric_data.model_dump()
    if 'grading_mode' not in rubric_dict:
        rubric_dict['grading_mode'] = 'ai'
    
    db_rubric = Rubric(
        **rubric_dict,
        user_id=current_user.id
    )
    
    db.add(db_rubric)
    db.commit()
    db.refresh(db_rubric)
    
    return db_rubric

@router.get("/", response_model=List[RubricSchema])
def get_my_rubrics(
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user),
    skip: int = 0,
    limit: int = 100
):
    """Get all rubrics created by current user"""
    
    rubrics = db.query(Rubric)\
        .filter(Rubric.user_id == current_user.id)\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    return rubrics

@router.get("/{rubric_id}", response_model=RubricSchema)
def get_rubric(
    rubric_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Get a specific rubric by ID"""
    
    rubric = db.query(Rubric)\
        .filter(Rubric.id == rubric_id)\
        .first()
    
    if not rubric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )
    
    # Check if user owns this rubric
    if rubric.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this rubric"
        )
    
    return rubric

@router.put("/{rubric_id}", response_model=RubricSchema)
def update_rubric(
    rubric_id: int,
    rubric_data: RubricUpdate,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Update a rubric"""
    
    rubric = db.query(Rubric)\
        .filter(Rubric.id == rubric_id)\
        .first()
    
    if not rubric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )
    
    if rubric.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this rubric"
        )
    
    # Update only provided fields
    for field, value in rubric_data.model_dump(exclude_unset=True).items():
        setattr(rubric, field, value)
    
    db.commit()
    db.refresh(rubric)
    
    return rubric

@router.delete("/{rubric_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rubric(
    rubric_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Delete a rubric"""
    
    rubric = db.query(Rubric)\
        .filter(Rubric.id == rubric_id)\
        .first()
    
    if not rubric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )
    
    if rubric.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this rubric"
        )
    
    db.delete(rubric)
    db.commit()
    
    return None