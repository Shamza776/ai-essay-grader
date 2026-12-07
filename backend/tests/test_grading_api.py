import io

from tests.conftest import SAMPLE_ESSAY

CRITERIA = [
    {"criterion": "Argument", "max_score": 10, "levels": [{"min_score": 8, "max_score": 10, "descriptor": "Clear thesis"}],
     "keywords": ["climate change", "emissions"]},
    {"criterion": "Evidence", "max_score": 10, "keywords": ["for example", "drought", "Kenya"]},
]


def make_rubric(client, headers, mode="hybrid", **extra):
    r = client.post("/api/rubrics/", headers=headers, json={"title": "Climate", "criteria": CRITERIA, "grading_mode": mode, **extra})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def upload(client, headers, rubric_id, text=SAMPLE_ESSAY, name="essay.txt"):
    return client.post("/api/essays/upload", headers=headers, data={"rubric_id": rubric_id},
                       files={"file": (name, io.BytesIO(text.encode()), "text/plain")}).json()["id"]


def upload_and_grade(client, headers, rubric_id, text=SAMPLE_ESSAY):
    eid = upload(client, headers, rubric_id, text)
    r = client.post(f"/api/essays/{eid}/process", headers=headers)
    assert r.status_code == 200, r.text
    return client.get(f"/api/essays/{eid}", headers=headers).json()


def test_hybrid_agreeing_passes_not_flagged(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 10, "Evidence": 10}, {"Argument": 9, "Evidence": 10}, {"Argument": 10, "Evidence": 9}]
    essay = upload_and_grade(client, auth_headers, make_rubric(client, auth_headers))
    assert essay["status"] == "graded" and essay["grading_mode"] == "hybrid"
    assert essay["total_score"] == 20
    assert not essay["needs_review"], essay["review_reasons"]
    assert essay["criteria_scores"][0]["pass_scores"] and essay["criteria_scores"][0]["scheme_score"] == 10
    assert len(fake_llm.calls) == 3


def test_ai_never_sees_student_identity(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 8, "Evidence": 8}]
    upload_and_grade(client, auth_headers, make_rubric(client, auth_headers, mode="ai"))
    sent = " ".join(m["content"] for call in fake_llm.calls for m in call)
    assert "Wanjiku" not in sent and "4521" not in sent and "[REDACTED]" in sent


def test_disagreement_and_bad_evidence_flagged(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 2, "Evidence": 9}, {"Argument": 9, "Evidence": 9}, {"Argument": 5, "Evidence": 9}]
    fake_llm.evidence = "a sentence the student never wrote"
    essay = upload_and_grade(client, auth_headers, make_rubric(client, auth_headers))
    reasons = " ".join(essay["review_reasons"])
    assert essay["needs_review"]
    assert "Argument: AI passes disagreed" in reasons
    assert "not in the essay" in reasons
    assert "AI gave 5 but the marking scheme gives 10" in reasons  # median 5 vs scheme 10


def test_scheme_mode_uses_no_ai(client, auth_headers, fake_llm):
    essay = upload_and_grade(client, auth_headers, make_rubric(client, auth_headers, mode="scheme"))
    assert fake_llm.calls == []
    assert essay["grading_mode"] == "scheme" and essay["total_score"] == 20


def test_scheme_rubric_requires_scheme_data(client, auth_headers):
    r = client.post("/api/rubrics/", headers=auth_headers, json={
        "title": "x", "grading_mode": "scheme", "criteria": [{"criterion": "Style", "max_score": 5}]})
    assert r.status_code == 422


def test_teacher_override_and_approve(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 2, "Evidence": 9}, {"Argument": 9, "Evidence": 9}, {"Argument": 5, "Evidence": 9}]
    essay = upload_and_grade(client, auth_headers, make_rubric(client, auth_headers, mode="ai"))
    assert essay["needs_review"]
    r = client.put(f"/api/essays/{essay['id']}/review", headers=auth_headers, json={
        "criteria_scores": [{"criterion": "Argument", "score": 7}], "teacher_comment": "Checked", "approve": True})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["total_score"] == 16 and out["reviewed_at"] and not out["needs_review"]
    assert out["criteria_scores"][0]["teacher_override"] is True
    assert out["grading_details"]["proposed_total"] == 14  # original AI proposal kept
    bad = client.put(f"/api/essays/{essay['id']}/review", headers=auth_headers,
                     json={"criteria_scores": [{"criterion": "Argument", "score": 99}]})
    assert bad.status_code == 400


def test_ai_failure_marks_essay_failed(client, auth_headers, monkeypatch):
    import app.services.ai_grader as ai_grader

    async def broken(*a, **k):
        raise RuntimeError("rate limited")
    monkeypatch.setattr(ai_grader, "chat_json", broken)
    eid = upload(client, auth_headers, make_rubric(client, auth_headers, mode="ai"))
    assert client.post(f"/api/essays/{eid}/process", headers=auth_headers).status_code == 500
    assert client.get(f"/api/essays/{eid}", headers=auth_headers).json()["status"] == "failed"


def test_other_users_cannot_see_or_review(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 9, "Evidence": 9}]
    essay = upload_and_grade(client, auth_headers, make_rubric(client, auth_headers))
    import uuid
    name = f"o{uuid.uuid4().hex[:8]}"
    client.post("/api/auth/register", json={"email": f"{name}@x.com", "username": name, "full_name": "O", "password": "pw"})
    other = {"Authorization": "Bearer " + client.post("/api/auth/login", data={"username": name, "password": "pw"}).json()["access_token"]}
    assert client.get(f"/api/essays/{essay['id']}", headers=other).status_code == 403
    assert client.put(f"/api/essays/{essay['id']}/review", headers=other, json={"approve": True}).status_code == 403


def test_export_and_batch(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 9, "Evidence": 9}]
    rid = make_rubric(client, auth_headers)
    ids = [upload(client, auth_headers, rid, name=f"e{i}.txt") for i in range(2)]
    job = client.post("/api/batch/process", headers=auth_headers, json={"essay_ids": ids, "rubric_id": rid}).json()
    job = client.get(f"/api/batch/jobs/{job['id']}", headers=auth_headers).json()
    assert job["status"] == "completed" and len(job["results"]) == 2
    r = client.get("/api/essays/export-data?file_format=csv", headers=auth_headers)
    assert r.status_code == 200 and "text/csv" in r.headers["content-type"]


def test_analytics_uses_percentages(client, auth_headers, fake_llm):
    fake_llm.scores = [{"Argument": 5, "Evidence": 5}]  # 10 of 20 points
    upload_and_grade(client, auth_headers, make_rubric(client, auth_headers, mode="ai"))
    summary = client.get("/api/analytics/summary", headers=auth_headers).json()
    assert summary["average_score"] == 50.0
    assert summary["score_distribution"]["50-59"] == 1


def test_excel_export_includes_review_columns(client, auth_headers, fake_llm):
    import pandas as pd
    fake_llm.scores = [{"Argument": 5, "Evidence": 5}]
    upload_and_grade(client, auth_headers, make_rubric(client, auth_headers, mode="ai"))
    r = client.get("/api/essays/export-data?file_format=excel", headers=auth_headers)
    df = pd.read_excel(io.BytesIO(r.content), sheet_name="Summary")
    assert {"Max Score", "Grading Mode", "Review Status"} <= set(df.columns)


def test_upload_extracts_text_and_ignores_client_path(client, auth_headers):
    import os
    rid = make_rubric(client, auth_headers)
    eid = upload(client, auth_headers, rid, name="../../evil.txt")
    essay = client.get(f"/api/essays/{eid}", headers=auth_headers).json()
    assert essay["extracted_text"].startswith("Name:")
    assert "evil" not in essay["file_path"] and not os.path.exists(essay["file_path"])


def test_daily_ai_limit(client, auth_headers, fake_llm, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "AI_DAILY_LIMIT_PER_USER", 1)
    fake_llm.scores = [{"Argument": 5, "Evidence": 5}]
    rid = make_rubric(client, auth_headers, mode="ai")
    upload_and_grade(client, auth_headers, rid)
    eid = upload(client, auth_headers, rid)
    r = client.post(f"/api/essays/{eid}/process", headers=auth_headers)
    assert r.status_code == 500 and "Daily AI grading limit" in r.json()["detail"]


def test_postgres_url_normalised():
    from app.core.database import _normalise_url
    assert _normalise_url("postgres://u:p@h/db") == "postgresql://u:p@h/db"
    assert _normalise_url("sqlite:///x.db") == "sqlite:///x.db"
