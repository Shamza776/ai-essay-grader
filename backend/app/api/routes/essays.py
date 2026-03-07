import os
import shutil
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List

from app.api import dependencies
from app.models.user import User
from app.models.essay import Essay
from app.models.rubric import Rubric
from app.schemas.essay import (
    EssayUploadResponse, 
    EssayStatus, 
    EssayResponse,
    GradeResponse
)
from app.core.config import settings

# Will create these services next
from app.services.ocr_service import extract_text_from_file
from app.services.grading_service import grade_essay

router = APIRouter()

# Ensure upload directory exists
UPLOAD_DIR = Path("./uploads/essays")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/upload", response_model=EssayUploadResponse)
async def upload_essay(
    file: UploadFile = File(...),
    rubric_id: int = Form(...),
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Upload a student essay (PDF or image)"""
    
    # Check if rubric exists and belongs to user
    rubric = db.query(Rubric).filter(
        Rubric.id == rubric_id,
        Rubric.user_id == current_user.id
    ).first()
    
    if not rubric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rubric not found"
        )
    
    # Validate file type
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed: {allowed_extensions}"
        )
    
    # Save file
    try:
        # Create unique filename to avoid collisions
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{current_user.id}_{timestamp}_{file.filename}"
        file_path = UPLOAD_DIR / safe_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Create database record
        db_essay = Essay(
            filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
            status="uploaded",
            user_id=current_user.id,
            rubric_id=rubric_id
        )
        
        db.add(db_essay)
        db.commit()
        db.refresh(db_essay)
        
        return EssayUploadResponse(
            id=db_essay.id,
            filename=file.filename,
            status="uploaded",
            message="File uploaded successfully. Processing will begin shortly."
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error saving file: {str(e)}"
        )

@router.get("/", response_model=List[EssayStatus])
def get_my_essays(
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user),
    skip: int = 0,
    limit: int = 100
):
    """Get all essays uploaded by current user"""
    
    essays = db.query(Essay)\
        .filter(Essay.user_id == current_user.id)\
        .order_by(Essay.uploaded_at.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    return essays

@router.get("/{essay_id}", response_model=EssayResponse)
def get_essay(
    essay_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Get detailed essay information including results"""
    
    essay = db.query(Essay)\
        .filter(Essay.id == essay_id)\
        .first()
    
    if not essay:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Essay not found"
        )
    
    if essay.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this essay"
        )
    
    return essay

@router.post("/{essay_id}/process", response_model=EssayStatus)
async def process_essay(
    essay_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Manually trigger processing for an essay"""
    
    essay = db.query(Essay)\
        .filter(Essay.id == essay_id)\
        .first()
    
    if not essay:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Essay not found"
        )
    
    if essay.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    # Update status
    essay.status = "processing"
    db.commit()
    
    # TODO: Trigger background task for OCR and grading
    # For now, we'll just return
    # We'll add the actual processing in the next step
    try:
        # Step 1: Extract text using OCR
        extracted_text = extract_text_from_file(essay.file_path)
        essay.extracted_text = extracted_text
        
        # Step 2: Grade the essay
        grading_result = await grade_essay(essay.id, db)
        
        # Step 3: Update essay with results
        essay.total_score = grading_result["total_score"]
        essay.criteria_scores = grading_result["criteria_scores"]
        essay.feedback = grading_result["feedback"]
        essay.status = "graded"
        essay.graded_at = datetime.now()
        
        db.commit()
        
    except Exception as e:
        essay.status = "failed"
        essay.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {str(e)}"
        )
    
    return essay

@router.delete("/{essay_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_essay(
    essay_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Delete an essay"""
    
    essay = db.query(Essay)\
        .filter(Essay.id == essay_id)\
        .first()
    
    if not essay:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Essay not found"
        )
    
    if essay.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    # Delete file from disk
    try:
        if os.path.exists(essay.file_path):
            os.remove(essay.file_path)
    except Exception as e:
        print(f"Error deleting file: {e}")
    
    # Delete from database
    db.delete(essay)
    db.commit()
    
    return None