"""Create (or refresh) the public demo account with a sample rubric and essays.

Usage:  python -m scripts.seed_demo
Env:    DEMO_USERNAME (default "demo"), DEMO_PASSWORD (default "demo1234")

Essays are graded with the marking scheme so seeding never uses AI quota.
Visitors can switch the rubric to hybrid or AI mode and press Re-grade.
"""
import asyncio
import os
from pathlib import Path

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.main import app  # noqa: F401  (creates tables)
from app.models.essay import Essay
from app.models.rubric import Rubric
from app.models.user import User
from app.services.processing import process_essay_record

USERNAME = os.getenv("DEMO_USERNAME", "demo")
PASSWORD = os.getenv("DEMO_PASSWORD", "demo1234")
SAMPLES = Path(__file__).resolve().parents[1] / "sample_essays"

RUBRIC = {
    "title": "Energy policy essay",
    "description": "Should Kenya expand geothermal power? Take a position and argue it with evidence.",
    "grading_mode": "scheme",
    "model_answer": (
        "Geothermal power provides reliable baseload electricity that does not depend on rainfall. "
        "Olkaria supplies a large share of Kenya's electricity. "
        "Geothermal energy reduces greenhouse gas emissions compared with fossil fuels. "
        "Displacement of local communities must be addressed through consent, compensation and benefit-sharing."
    ),
    "criteria": [
        {"criterion": "Thesis and argument", "max_score": 10,
         "levels": [{"min_score": 8, "max_score": 10, "descriptor": "Clear position argued consistently throughout"},
                    {"min_score": 4, "max_score": 7, "descriptor": "Position stated but argued unevenly"},
                    {"min_score": 0, "max_score": 3, "descriptor": "No clear position on the question"}],
         "keywords": ["geothermal", "should", "in conclusion|to conclude"]},
        {"criterion": "Evidence", "max_score": 10,
         "levels": [{"min_score": 8, "max_score": 10, "descriptor": "Specific, accurate Kenyan examples that support each point"},
                    {"min_score": 4, "max_score": 7, "descriptor": "Some relevant examples, mostly general"},
                    {"min_score": 0, "max_score": 3, "descriptor": "Little or no supporting evidence"}],
         "keywords": ["Olkaria", "drought", "for example|for instance", "diesel|fossil fuel", "2022|half|megawatt|percent"]},
        {"criterion": "Counter-argument", "max_score": 10,
         "levels": [{"min_score": 8, "max_score": 10, "descriptor": "Presents a real objection fairly and answers it convincingly"},
                    {"min_score": 4, "max_score": 7, "descriptor": "Mentions an objection with a thin response"},
                    {"min_score": 0, "max_score": 3, "descriptor": "No opposing view considered"}],
         "keywords": ["critics|opponents|some people", "however", "community|communities", "compensation|consent|benefit"]},
    ],
}


async def main() -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == USERNAME).first()
        if user:
            db.delete(user)  # cascades to the demo user's rubrics and essays
            db.commit()
        user = User(email=f"{USERNAME}@example.com", username=USERNAME, full_name="Demo Teacher",
                    hashed_password=get_password_hash(PASSWORD), is_active=True)
        db.add(user)
        db.commit()

        rubric = Rubric(user_id=user.id, **RUBRIC)
        db.add(rubric)
        db.commit()

        for path in sorted(SAMPLES.glob("*.txt")):
            text = path.read_text(encoding="utf-8")
            essay = Essay(filename=f"sample_{path.name}", file_path=f"seed://{path.name}", file_size=len(text),
                          extracted_text=text, status="uploaded", user_id=user.id, rubric_id=rubric.id)
            db.add(essay)
            db.commit()
            result = await process_essay_record(essay, db)
            print(f"{essay.filename}: {result['total_score']}/30")
        print(f"Demo account ready: {USERNAME} / {PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
