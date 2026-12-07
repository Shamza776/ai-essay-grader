"""Grade an essay with the rubric's chosen mode and decide whether it needs review.

Modes:
  scheme  - rule-based marking scheme only (no AI)
  ai      - AI grading against rubric level descriptors
  hybrid  - both; AI score is proposed, scheme score shown beside it, and large
            gaps between the two are flagged for the teacher
"""
from datetime import datetime, timedelta
from typing import Any

from app.core.config import settings
from app.models.essay import Essay
from app.models.rubric import Rubric
from app.services.ai_grader import grade_with_ai
from app.services.anonymizer import anonymize
from app.services.scheme_grader import grade_with_scheme, scheme_feedback

MODES = ("scheme", "ai", "hybrid")
MIN_WORDS = 50


def normalise_mode(mode: str | None) -> str:
    # Older rubrics used "model_answer"; that maps to the marking-scheme mode
    if mode == "model_answer":
        return "scheme"
    return mode if mode in MODES else "hybrid"


def check_ai_quota(db, user_id: int) -> None:
    limit = settings.AI_DAILY_LIMIT_PER_USER
    if limit <= 0:
        return
    since = datetime.now() - timedelta(days=1)
    used = db.query(Essay).filter(
        Essay.user_id == user_id,
        Essay.graded_at >= since,
        Essay.grading_mode.in_(["ai", "hybrid"]),
    ).count()
    if used >= limit:
        raise ValueError(f"Daily AI grading limit reached ({limit} essays per 24 hours). Try a marking-scheme rubric or come back later.")


def review_reasons(mode: str, ai: dict | None, scheme: dict | None, word_count: int) -> list[str]:
    reasons = []
    threshold = settings.DISAGREEMENT_THRESHOLD
    if word_count < MIN_WORDS:
        reasons.append(f"Very short essay ({word_count} words); text extraction may have failed.")
    if ai:
        if ai["passes_failed"]:
            reasons.append(f"{len(ai['passes_failed'])} of {ai['passes_completed'] + len(ai['passes_failed'])} AI passes failed.")
        for c in ai["criteria"]:
            if c["spread"] > threshold * c["max_score"]:
                reasons.append(f"{c['criterion']}: AI passes disagreed (scores {', '.join(f'{s:g}' for s in c['pass_scores'])}).")
            if c["unverified_evidence"]:
                reasons.append(f"{c['criterion']}: AI quoted text that is not in the essay.")
    if ai and scheme and mode == "hybrid":
        for a, s in zip(ai["criteria"], scheme["criteria"]):
            if s is not None and abs(a["score"] - s["score"]) > threshold * a["max_score"]:
                reasons.append(f"{a['criterion']}: AI gave {a['score']:g} but the marking scheme gives {s['score']:g}.")
    return reasons


async def grade_essay(essay_id: int, db) -> dict[str, Any]:
    essay = db.query(Essay).filter(Essay.id == essay_id).first()
    rubric = db.query(Rubric).filter(Rubric.id == essay.rubric_id).first()
    if not essay.extracted_text or not essay.extracted_text.strip():
        raise ValueError("Essay has no extracted text")

    mode = normalise_mode(rubric.grading_mode)
    text = essay.extracted_text
    word_count = len(text.split())

    scheme = None
    if mode in ("scheme", "hybrid"):
        scheme = grade_with_scheme(text, rubric.criteria, rubric.model_answer)
        if mode == "scheme" and not scheme["complete"]:
            missing = [c["criterion"] for c, r in zip(rubric.criteria, scheme["criteria"]) if r is None]
            raise ValueError(f"No keywords, key points or model answer for: {', '.join(missing)}")

    ai = None
    if mode in ("ai", "hybrid"):
        check_ai_quota(db, essay.user_id)
        ai = await grade_with_ai(anonymize(text), rubric)

    if ai:
        criteria_scores = [
            {**c, "scheme_score": (s["score"] if s else None)} if scheme else c
            for c, s in zip(ai["criteria"], scheme["criteria"] if scheme else [None] * len(ai["criteria"]))
        ]
        total = ai["total_score"]
        feedback = ai["overall_feedback"]
    else:
        criteria_scores = [
            {"criterion": s["criterion"], "score": s["score"], "max_score": s["max_score"],
             "matched_keywords": s["matched_keywords"], "missing_keywords": s["missing_keywords"],
             "covered_points": s["covered_points"], "missed_points": s["missed_points"]}
            for s in scheme["criteria"]
        ]
        total = scheme["total_score"]
        feedback = scheme_feedback(scheme)

    reasons = review_reasons(mode, ai, scheme, word_count)
    return {
        "total_score": total,
        "criteria_scores": criteria_scores,
        "feedback": feedback,
        "grading_mode": mode,
        "needs_review": bool(reasons),
        "review_reasons": reasons,
        "details": {
            "mode": mode,
            "ai": ai,
            "scheme": scheme,
            "proposed_total": total,
            "proposed_criteria_scores": criteria_scores,
            "word_count": word_count,
        },
    }
