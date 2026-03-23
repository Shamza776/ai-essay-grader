import os
import shutil
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List

from app.services.export_service import generate_report
from fastapi.responses import StreamingResponse
from typing import Optional 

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

@router.post("/upload", response_model=EssayUploadResponse)
async def upload_essay(
    file: UploadFile = File(...),
    rubric_id: int = Form(...),
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Upload a student essay (PDF or image)"""
    
    try:
        print(f"Upload attempt - User: {current_user.id}, Rubric ID: {rubric_id}, File: {file.filename}")
        
        # Check if rubric exists and belongs to user
        rubric = db.query(Rubric).filter(
            Rubric.id == rubric_id,
            Rubric.user_id == current_user.id
        ).first()
        
        if not rubric:
            print(f"Rubric {rubric_id} not found for user {current_user.id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rubric not found"
            )
        
        print(f"Found rubric: {rubric.title}")
        
        # Validate file type
        allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.txt']
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed: {allowed_extensions}"
            )
        
        # Save file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{current_user.id}_{timestamp}_{file.filename}"
        file_path = UPLOAD_DIR / safe_filename
        
        print(f"Saving to: {file_path}")
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        print(f"File saved, size: {file_size} bytes")
        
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
        
        print(f"Essay created with ID: {db_essay.id}")
        
        return EssayUploadResponse(
            id=db_essay.id,
            filename=file.filename,
            status="uploaded",
            message="File uploaded successfully. Processing will begin shortly."
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        print(f"ERROR in upload: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )

# Ensure upload directory exists
UPLOAD_DIR = Path("./uploads/essays")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/{essay_id}/process", response_model=EssayStatus)
async def process_essay(
    essay_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Process essay: OCR and grading"""
    
    print(f"\n=== PROCESSING ESSAY {essay_id} ===")
    
    essay = db.query(Essay).filter(Essay.id == essay_id).first()
    
    if not essay:
        raise HTTPException(status_code=404, detail="Essay not found")
    
    if essay.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    print(f"Essay found: {essay.filename}")
    print(f"Rubric ID: {essay.rubric_id}")
    print(f"Status: {essay.status}")
    
    # Check if rubric exists
    rubric = db.query(Rubric).filter(Rubric.id == essay.rubric_id).first()
    if not rubric:
        print(f"ERROR: Rubric {essay.rubric_id} not found!")
        raise HTTPException(
            status_code=404,
            detail=f"Rubric {essay.rubric_id} not found"
        )
    
    print(f"Rubric found: {rubric.title}")
    
    # Update status to processing
    essay.status = "processing"
    db.commit()
    
    try:
        # Step 1: Extract text using OCR
        print("Extracting text from file...")
        extracted_text = extract_text_from_file(essay.file_path)
        essay.extracted_text = extracted_text
        print(f"Extracted {len(extracted_text)} characters")
        
        # Step 2: Grade the essay
        print("Grading essay...")
        grading_result = await grade_essay(essay.id, db)
        print(f"Grading result: {grading_result}")
        
        # Step 3: Update essay with results
        essay.total_score = grading_result["total_score"]
        essay.criteria_scores = grading_result["criteria_scores"]
        essay.feedback = grading_result["feedback"]
        essay.status = "graded"
        essay.graded_at = datetime.now()
        
        db.commit()
        print("Essay graded successfully!")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        essay.status = "failed"
        essay.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {str(e)}"
        )
    
    return essay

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

@router.get("/export")
def export_essays(
    format: str = "csv",  # "csv" or "excel"
    status: Optional[str] = None,  # filter by status
    from_date: Optional[str] = None,  # filter by date
    to_date: Optional[str] = None,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Export essays data to CSV or Excel"""
    
    # Build query
    query = db.query(Essay).filter(Essay.user_id == current_user.id)
    
    # Apply filters
    if status:
        query = query.filter(Essay.status == status)
    
    if from_date:
        query = query.filter(Essay.uploaded_at >= from_date)
    
    if to_date:
        query = query.filter(Essay.uploaded_at <= to_date)
    
    # Get essays
    essays = query.order_by(Essay.uploaded_at.desc()).all()
    
    # Convert to dict for export
    essays_data = []
    for essay in essays:
        essays_data.append({
            "id": essay.id,
            "filename": essay.filename,
            "uploaded_at": essay.uploaded_at,
            "graded_at": essay.graded_at,
            "status": essay.status,
            "total_score": essay.total_score,
            "criteria_scores": essay.criteria_scores,
            "feedback": essay.feedback,
            "extracted_text": essay.extracted_text[:500] + "..." if essay.extracted_text and len(essay.extracted_text) > 500 else essay.extracted_text
        })
    
    # Generate export
    return generate_report(essays_data, format)

@router.post("/batch/export")
def export_selected_essays(
    essay_ids: List[int],
    format: str = "csv",
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Export specific essays by ID"""
    
    essays = db.query(Essay).filter(
        Essay.id.in_(essay_ids),
        Essay.user_id == current_user.id
    ).all()
    
    if len(essays) != len(essay_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more essays not found"
        )
    
    essays_data = []
    for essay in essays:
        essays_data.append({
            "id": essay.id,
            "filename": essay.filename,
            "uploaded_at": essay.uploaded_at,
            "graded_at": essay.graded_at,
            "status": essay.status,
            "total_score": essay.total_score,
            "criteria_scores": essay.criteria_scores,
            "feedback": essay.feedback
        })
    
    return generate_report(essays_data, format)