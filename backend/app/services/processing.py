"""Shared pipeline for turning an uploaded essay into a graded one."""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.essay import Essay
from app.services.grading_service import grade_essay
from app.services.ocr_service import extract_text_from_file

logger = logging.getLogger(__name__)


async def process_essay_record(essay: Essay, db: Session) -> dict:
    """Extract text (if needed), grade, and save the results on the essay.

    Sets status to "graded" on success or "failed" (with error_message) on
    failure, commits either way, and re-raises any error to the caller.
    """
    start_time = datetime.now()
    essay.status = "processing"
    essay.error_message = None
    db.commit()

    try:
        if not essay.extracted_text:
            essay.extracted_text = extract_text_from_file(essay.file_path)
            db.commit()

        result = await grade_essay(essay.id, db)

        essay.total_score = result["total_score"]
        essay.criteria_scores = result["criteria_scores"]
        essay.feedback = result["feedback"]
        essay.grading_mode = result["grading_mode"]
        essay.grading_details = result["details"]
        essay.needs_review = result["needs_review"]
        essay.review_reasons = result["review_reasons"]
        essay.reviewed_at = None
        essay.teacher_comment = None
        essay.status = "graded"
        essay.graded_at = datetime.now()
        essay.processing_time = (datetime.now() - start_time).total_seconds()
        db.commit()
        return result
    except Exception as e:
        logger.exception("Processing essay %s failed", essay.id)
        db.rollback()
        essay.status = "failed"
        essay.error_message = str(e)
        db.commit()
        raise
