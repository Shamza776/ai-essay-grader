import os
import sys
import tempfile
from pathlib import Path

import pytest

# Isolated database and settings before the app is imported
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["LLM_API_KEY"] = "test-key"
os.chdir(_tmp)  # uploads/ is created relative to the working directory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

SAMPLE_ESSAY = (
    "Name: Jane Wanjiku\nAdm No: ADM/4521/2023\n\n"
    "Climate change is driven mainly by greenhouse gas emissions from burning fossil fuels. "
    "Carbon dioxide traps heat in the atmosphere, which raises global temperatures. "
    "For example, Kenya has seen longer droughts that hurt farmers in the north. "
    "Governments should invest in renewable energy such as solar and geothermal power, "
    "and protect forests that absorb carbon. In conclusion, cutting emissions now protects "
    "food security and livelihoods for the next generation."
)


class FakeLLM:
    """Stands in for the AI provider. `scores` is a list of per-pass {criterion: score} dicts."""

    def __init__(self):
        self.scores = None
        self.evidence = "Carbon dioxide traps heat in the atmosphere"
        self.calls = []

    async def __call__(self, messages, temperature=0.3, retries=2):
        self.calls.append(messages)
        i = len(self.calls) - 1
        per_pass = self.scores[i % len(self.scores)]
        return {
            "criteria": [
                {"criterion": name, "score": score, "level": "band", "evidence": [self.evidence],
                 "justification": "ok"}
                for name, score in per_pass.items()
            ],
            "overall_feedback": f"feedback from pass {i}",
        }


@pytest.fixture
def fake_llm(monkeypatch):
    fake = FakeLLM()
    import app.services.ai_grader as ai_grader
    monkeypatch.setattr(ai_grader, "chat_json", fake)
    return fake


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers(client):
    import uuid
    name = f"t{uuid.uuid4().hex[:8]}"
    client.post("/api/auth/register", json={"email": f"{name}@x.com", "username": name, "full_name": "T", "password": "pw&+ 1"})
    token = client.post("/api/auth/login", data={"username": name, "password": "pw&+ 1"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
