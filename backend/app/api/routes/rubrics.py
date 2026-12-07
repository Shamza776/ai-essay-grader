from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import ValidationError
import logging

from app.api import dependencies
from app.models.user import User
from app.models.rubric import Rubric
from app.schemas.rubric import RubricCreate, RubricUpdate, Rubric as RubricSchema

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/", response_model=RubricSchema)
def create_rubric(
    rubric_data: RubricCreate,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Create a new grading rubric"""
    
    logger.info(f"Creating rubric for user {current_user.id}")
    logger.info(f"Received data: {rubric_data}")
    
    try:
        rubric_dict = rubric_data.model_dump()
        
        # Ensure grading_mode exists
        if 'grading_mode' not in rubric_dict:
            rubric_dict['grading_mode'] = 'ai'
            logger.info("Added default grading_mode")
        
        # Create rubric
        db_rubric = Rubric(
            title=rubric_dict['title'],
            description=rubric_dict.get('description'),
            criteria=rubric_dict['criteria'],
            model_answer=rubric_dict.get('model_answer'),
            grading_mode=rubric_dict['grading_mode'],
            user_id=current_user.id
        )
        
        logger.info(f"Created rubric object: {db_rubric}")
        
        db.add(db_rubric)
        db.commit()
        db.refresh(db_rubric)
        
        logger.info(f"Rubric saved with ID: {db_rubric.id}")
        
        return db_rubric
        
    except Exception as e:
        logger.error(f"Error creating rubric: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating rubric: {str(e)}"
        )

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
    
    # Update only provided fields, then re-check marking-scheme requirements
    updates = rubric_data.model_dump(exclude_unset=True)
    merged = {
        "title": rubric.title, "description": rubric.description, "criteria": rubric.criteria,
        "model_answer": rubric.model_answer, "grading_mode": rubric.grading_mode or "hybrid", **updates,
    }
    try:
        validated = RubricCreate.model_validate(merged)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_url=False, include_context=False))
    for field in updates:
        setattr(rubric, field, getattr(validated, field) if field != "criteria" else validated.model_dump()["criteria"])
    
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