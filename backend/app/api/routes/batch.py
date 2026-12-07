from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.api import dependencies
from app.models.user import User
from app.models.batch import BatchJob as BatchJobModel
from app.models.essay import Essay
from app.schemas.batch import BatchCreate, BatchStatus, BatchJob
from app.core.database import SessionLocal
from app.models.rubric import Rubric
from app.services.processing import process_essay_record

router = APIRouter()

@router.post("/process", response_model=BatchJob)
async def create_batch_job(
    batch_data: BatchCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Create a batch job to process multiple essays"""
    
    # Validate essays exist and belong to user
    essays = db.query(Essay).filter(
        Essay.id.in_(batch_data.essay_ids),
        Essay.user_id == current_user.id
    ).all()
    
    if len(essays) != len(batch_data.essay_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more essays not found or not owned by you"
        )
    
    rubric = db.query(Rubric).filter(
        Rubric.id == batch_data.rubric_id,
        Rubric.user_id == current_user.id
    ).first()
    if not rubric:
        raise HTTPException(status_code=404, detail="Rubric not found")

    # Create batch job
    db_batch = BatchJobModel(
        essay_ids=batch_data.essay_ids,
        rubric_id=batch_data.rubric_id,
        user_id=current_user.id,
        status="pending"
    )
    
    db.add(db_batch)
    db.commit()
    db.refresh(db_batch)
    
    # Start processing in background
    background_tasks.add_task(process_batch, db_batch.id)
    
    return db_batch

@router.get("/jobs", response_model=List[BatchJob])
def get_my_batch_jobs(
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user),
    skip: int = 0,
    limit: int = 50
):
    """Get all batch jobs for current user"""
    
    jobs = db.query(BatchJobModel)\
        .filter(BatchJobModel.user_id == current_user.id)\
        .order_by(BatchJobModel.created_at.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    return jobs

@router.get("/jobs/{job_id}", response_model=BatchJob)
def get_batch_job(
    job_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Get status of a batch job"""
    
    job = db.query(BatchJobModel)\
        .filter(BatchJobModel.id == job_id)\
        .first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return job

@router.get("/jobs/{job_id}/status", response_model=BatchStatus)
def get_batch_status(
    job_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Get progress status of a batch job"""
    
    job = db.query(BatchJobModel)\
        .filter(BatchJobModel.id == job_id)\
        .first()
    
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Job not found")
    
    completed = len(job.results) if job.results else 0
    total = len(job.essay_ids)
    progress = int((completed / total) * 100) if total > 0 else 0
    
    return BatchStatus(
        job_id=job.id,
        status=job.status,
        progress=progress,
        completed=completed,
        total=total
    )

# Background processing function
async def process_batch(job_id: int):
    """Process all essays in a batch job.

    Runs after the response is sent, so it opens its own DB session instead of
    reusing the request's (which is closed by then).
    """
    db = SessionLocal()
    try:
        job = db.query(BatchJobModel).filter(BatchJobModel.id == job_id).first()
        if not job:
            return

        job.status = "processing"
        job.started_at = datetime.now()
        db.commit()

        results = []
        errors = []
        total = len(job.essay_ids)

        for i, essay_id in enumerate(job.essay_ids):
            essay = db.query(Essay).filter(
                Essay.id == essay_id, Essay.user_id == job.user_id
            ).first()
            try:
                if not essay:
                    raise ValueError("Essay not found")
                # Grade every essay in the batch against the rubric chosen for the batch
                essay.rubric_id = job.rubric_id
                result = await process_essay_record(essay, db)
                results.append({
                    "essay_id": essay_id,
                    "success": True,
                    "total_score": result["total_score"],
                })
            except Exception as e:
                errors.append({"essay_id": essay_id, "error": str(e)})

            # Reassign so SQLAlchemy notices the JSON column changed
            job.results = list(results)
            job.progress = int(((i + 1) / total) * 100) if total else 100
            db.commit()

        job.status = "completed" if not errors else "completed_with_errors"
        job.error_log = errors or None
        job.completed_at = datetime.now()
        job.progress = 100
        db.commit()
    except Exception as e:
        db.rollback()
        job = db.query(BatchJobModel).filter(BatchJobModel.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_log = [{"fatal": str(e)}]
            job.completed_at = datetime.now()
            db.commit()
    finally:
        db.close()
