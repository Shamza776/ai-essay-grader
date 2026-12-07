from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import Dict, Any, List
from datetime import datetime, timedelta

from app.api import dependencies
from app.models.user import User
from app.models.essay import Essay
from app.models.rubric import Rubric

router = APIRouter()


def pct(essay) -> float | None:
    """Score as a percentage of the rubric's maximum, so rubrics of any size compare fairly."""
    if essay.total_score is None:
        return None
    max_total = sum(float(c.get("max_score") or 0) for c in (essay.criteria_scores or []))
    return round(essay.total_score / max_total * 100, 2) if max_total else None

@router.get("/summary")
def get_analytics_summary(
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user),
    days: int = 30
):
    """Get overall analytics summary for the last N days"""
    
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Get all essays for this user
    essays = db.query(Essay).filter(
        Essay.user_id == current_user.id,
        Essay.status == "graded",
        Essay.graded_at >= cutoff_date
    ).all()
    
    if not essays:
        return {
            "total_essays": 0,
            "average_score": 0,
            "highest_score": 0,
            "lowest_score": 0,
            "total_processing_time": 0,
            "average_processing_time": 0,
            "scores_by_rubric": {},
            "daily_submissions": [],
            "score_distribution": {
                "90-100": 0, "80-89": 0, "70-79": 0, "60-69": 0,
                "50-59": 0, "40-49": 0, "below_40": 0
            }
        }
    
    # Calculate statistics
    scores = [pct(e) for e in essays if pct(e) is not None]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    # Scores by rubric
    rubric_scores = {}
    for essay in essays:
        rubric_id = essay.rubric_id
        if rubric_id not in rubric_scores:
            rubric_scores[rubric_id] = {
                "count": 0,
                "total": 0,
                "scores": []
            }
        rubric_scores[rubric_id]["count"] += 1
        rubric_scores[rubric_id]["total"] += pct(essay) or 0
        rubric_scores[rubric_id]["scores"].append(pct(essay) or 0)
    
    # Calculate averages by rubric
    for rubric_id, data in rubric_scores.items():
        rubric = db.query(Rubric).filter(Rubric.id == rubric_id).first()
        data["average"] = data["total"] / data["count"]
        data["rubric_title"] = rubric.title if rubric else f"Rubric {rubric_id}"
        del data["total"]
        del data["scores"]
    
    # Daily submissions
    daily = {}
    for i in range(days):
        day = (datetime.now() - timedelta(days=i)).date()
        daily[day.isoformat()] = 0
    
    for essay in essays:
        day = essay.uploaded_at.date().isoformat()
        if day in daily:
            daily[day] += 1
    
    daily_list = [{"date": k, "count": v} for k, v in sorted(daily.items())]
    
    # Score distribution
    distribution = {
        "90-100": 0, "80-89": 0, "70-79": 0, "60-69": 0,
        "50-59": 0, "40-49": 0, "below_40": 0
    }
    
    for score in scores:
        if score >= 90:
            distribution["90-100"] += 1
        elif score >= 80:
            distribution["80-89"] += 1
        elif score >= 70:
            distribution["70-79"] += 1
        elif score >= 60:
            distribution["60-69"] += 1
        elif score >= 50:
            distribution["50-59"] += 1
        elif score >= 40:
            distribution["40-49"] += 1
        else:
            distribution["below_40"] += 1
    
    return {
        "total_essays": len(essays),
        "average_score": round(avg_score, 2),
        "highest_score": max(scores) if scores else 0,
        "lowest_score": min(scores) if scores else 0,
        "total_processing_time": round(sum((e.graded_at - e.uploaded_at).total_seconds() for e in essays if e.graded_at and e.graded_at > e.uploaded_at) / 60, 2),
        "average_processing_time": round(sum((e.graded_at - e.uploaded_at).total_seconds() / 60 for e in essays if e.graded_at) / len(essays), 2) if essays else 0,
        "scores_by_rubric": rubric_scores,
        "daily_submissions": daily_list,
        "score_distribution": distribution
    }

@router.get("/rubric/{rubric_id}")
def get_rubric_analytics(
    rubric_id: int,
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user)
):
    """Get detailed analytics for a specific rubric"""
    
    # Check rubric ownership
    rubric = db.query(Rubric).filter(
        Rubric.id == rubric_id,
        Rubric.user_id == current_user.id
    ).first()
    
    if not rubric:
        raise HTTPException(status_code=404, detail="Rubric not found")
    
    # Get essays using this rubric
    essays = db.query(Essay).filter(
        Essay.rubric_id == rubric_id,
        Essay.status == "graded"
    ).all()
    
    if not essays:
        return {
            "rubric_title": rubric.title,
            "total_essays": 0,
            "average_score": 0,
            "criterion_performance": []
        }
    
    # Analyze criterion performance
    criterion_stats = {}
    for criterion in rubric.criteria:
        criterion_stats[criterion["criterion"]] = {
            "max_score": criterion["max_score"],
            "scores": [],
            "average": 0
        }
    
    for essay in essays:
        if essay.criteria_scores:
            for criterion_score in essay.criteria_scores:
                criterion_name = criterion_score["criterion"]
                if criterion_name in criterion_stats:
                    criterion_stats[criterion_name]["scores"].append(criterion_score["score"])
    
    # Calculate averages
    criterion_performance = []
    for name, stats in criterion_stats.items():
        if stats["scores"]:
            avg = sum(stats["scores"]) / len(stats["scores"])
            max_score = stats["max_score"]
            percentage = (avg / max_score) * 100 if max_score > 0 else 0
            criterion_performance.append({
                "criterion": name,
                "average_score": round(avg, 2),
                "max_score": max_score,
                "percentage": round(percentage, 2),
                "sample_size": len(stats["scores"])
            })
    
    return {
        "rubric_title": rubric.title,
        "total_essays": len(essays),
        "average_score": round(sum(pct(e) or 0 for e in essays) / len(essays), 2),
        "criterion_performance": criterion_performance
    }

@router.get("/trends")
def get_grading_trends(
    db: Session = Depends(dependencies.get_db),
    current_user: User = Depends(dependencies.get_current_active_user),
    weeks: int = 12
):
    """Get weekly grading trends"""
    
    cutoff_date = datetime.now() - timedelta(weeks=weeks)
    
    essays = db.query(Essay).filter(
        Essay.user_id == current_user.id,
        Essay.status == "graded",
        Essay.graded_at >= cutoff_date
    ).all()
    
    weekly_data = {}
    
    for essay in essays:
        # Get week number
        week = essay.graded_at.strftime("%Y-W%U")
        if week not in weekly_data:
            weekly_data[week] = {
                "week": week,
                "count": 0,
                "total_score": 0,
                "scores": []
            }
        
        weekly_data[week]["count"] += 1
        if pct(essay) is not None:
            weekly_data[week]["total_score"] += pct(essay)
            weekly_data[week]["scores"].append(pct(essay))
    
    # Calculate averages
    result = []
    for week, data in sorted(weekly_data.items()):
        result.append({
            "week": week,
            "essay_count": data["count"],
            "average_score": round(data["total_score"] / data["count"], 2) if data["count"] > 0 else 0
        })
    
    return result