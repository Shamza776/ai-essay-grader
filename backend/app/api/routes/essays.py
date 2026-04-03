import os
import shutil
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List
import logging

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

# Import services
from app.services.ocr_service import extract_text_from_file
from app.services.grading_service import grade_essay

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
    
    try:
        logger.info(f"Upload attempt - User: {current_user.id}, Rubric ID: {rubric_id}, File: {file.filename}")
        
        # Check if rubric exists and belongs to user
        rubric = db.query(Rubric).filter(
            Rubric.id == rubric_id,
            Rubric.user_id == current_user.id
        ).first()
        
        if not rubric:
            logger.error(f"Rubric {rubric_id} not found for user {current_user.id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rubric not found"
            )
        
        logger.info(f"Found rubric: {rubric.title}")
        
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
        
        logger.info(f"Saving to: {file_path}")
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        logger.info(f"File saved, size: {file_size} bytes")
        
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
        
        logger.info(f"Essay created with ID: {db_essay.id}")
        
        return EssayUploadResponse(
            id=db_essay.id,
            filename=file.filename,
            status="uploaded",
            message="File uploaded successfully. Processing will begin shortly."
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"ERROR in upload: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )

@router.post("/{essay_id}/process", response_model=EssayStatus)
async def process_essay(
    essay_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Process essay: OCR and grading"""
    
    start_time = datetime.now()
    logger.info(f"\n=== PROCESSING ESSAY {essay_id} ===")
    
    essay = db.query(Essay).filter(Essay.id == essay_id).first()
    
    if not essay:
        raise HTTPException(status_code=404, detail="Essay not found")
    
    if essay.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    logger.info(f"Essay found: {essay.filename}")
    logger.info(f"Rubric ID: {essay.rubric_id}")
    logger.info(f"Status: {essay.status}")
    
    # Check if rubric exists
    rubric = db.query(Rubric).filter(Rubric.id == essay.rubric_id).first()
    if not rubric:
        logger.error(f"ERROR: Rubric {essay.rubric_id} not found!")
        raise HTTPException(
            status_code=404,
            detail=f"Rubric {essay.rubric_id} not found"
        )
    
    logger.info(f"Rubric found: {rubric.title}")
    
    # Update status to processing
    essay.status = "processing"
    db.commit()
    
    try:
        # Step 1: Extract text using OCR
        logger.info("Extracting text from file...")
        extracted_text = extract_text_from_file(essay.file_path)
        essay.extracted_text = extracted_text
        logger.info(f"Extracted {len(extracted_text)} characters")
        
        # Step 2: Grade the essay
        logger.info("Grading essay...")
        grading_result = await grade_essay(essay.id, db)
        logger.info(f"Grading result: {grading_result}")
        
        # Step 3: Update essay with results
        essay.total_score = grading_result["total_score"]
        essay.criteria_scores = grading_result["criteria_scores"]
        essay.feedback = grading_result["feedback"]
        essay.status = "graded"
        essay.graded_at = datetime.now()
        
        # Calculate processing time
        end_time = datetime.now()
        processing_seconds = (end_time - start_time).total_seconds()
        essay.processing_time = processing_seconds
        
        db.commit()
        logger.info(f"Essay graded successfully in {processing_seconds:.2f} seconds!")
        
    except Exception as e:
        logger.error(f"ERROR: {str(e)}")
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
            logger.info(f"Deleted file: {essay.file_path}")
    except Exception as e:
        logger.error(f"Error deleting file: {e}")
    
    # Delete from database
    db.delete(essay)
    db.commit()
    
    return None

@router.get("/export")
def export_essays(
    format: str = "csv",
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Export essays data to CSV or Excel"""
    
    print(f"Export request - format: {format}, status: {status}, from_date: {from_date}, to_date: {to_date}")
    
    # Build query
    query = db.query(Essay).filter(Essay.user_id == current_user.id)
    
    # Apply filters - only if values are provided and valid
    if status and status != 'null' and status != 'undefined' and status != '':
        print(f"Filtering by status: {status}")
        query = query.filter(Essay.status == status)
    
    if from_date and from_date != 'null' and from_date != 'undefined':
        try:
            query = query.filter(Essay.uploaded_at >= from_date)
        except Exception as e:
            print(f"Error parsing from_date: {e}")
    
    if to_date and to_date != 'null' and to_date != 'undefined':
        try:
            query = query.filter(Essay.uploaded_at <= to_date)
        except Exception as e:
            print(f"Error parsing to_date: {e}")
    
    # Get essays
    essays = query.order_by(Essay.uploaded_at.desc()).all()
    print(f"Found {len(essays)} essays for export")
    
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
            "processing_time": getattr(essay, 'processing_time', None),
            "extracted_text": essay.extracted_text[:500] + "..." if essay.extracted_text and len(essay.extracted_text) > 500 else essay.extracted_text
        })
    
    # Generate export
    try:
        return generate_report(essays_data, format)
    except Exception as e:
        print(f"Error generating report: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate export: {str(e)}"
        )
    
@router.get("/export-data")
def export_essays_data(
    file_format: str = "csv",
    status_filter: Optional[str] = None,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Export essays data to CSV or Excel"""
    
    print(f"Export request - format: {file_format}, status: {status_filter}")
    
    # Build query
    query = db.query(Essay).filter(Essay.user_id == current_user.id)
    
    if status_filter and status_filter not in ['null', 'undefined', '']:
        query = query.filter(Essay.status == status_filter)
    
    essays = query.order_by(Essay.uploaded_at.desc()).all()
    print(f"Found {len(essays)} essays for export")
    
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
        })
    
    return generate_report(essays_data, file_format)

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
            "feedback": essay.feedback,
            "processing_time": getattr(essay, 'processing_time', None)
        })
    
    return generate_report(essays_data, format)