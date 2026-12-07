# AI Essay Grader

[![CI](https://github.com/Shamza776/ai-essay-grader/actions/workflows/ci.yml/badge.svg)](https://github.com/Shamza776/ai-essay-grader/actions/workflows/ci.yml)

Grade student essays against **your own rubric**, using a deterministic marking scheme, an AI model, or both. The AI's bias is kept in check by anonymising essays, requiring quoted evidence and running independent passes. Disagreements are flagged, and the teacher always approves the final mark.

**Live demo:** [ai-essay-grader-five.vercel.app](https://ai-essay-grader-five.vercel.app). Click **Try the demo** on the login page; no sign-up needed. The API runs on Render's free tier, so the first request after a quiet spell can take about a minute while it wakes up.

![An essay graded live by Gemini in hybrid mode: three AI passes per criterion, quoted evidence, the marking-scheme score alongside, and a flag where the two disagree](docs/screenshots/essay-hybrid.png)

_A real hybrid grade from the live demo. The AI's three passes agreed with each other, but on Counter-argument it gave 6 where the marking scheme gave 2.5, so the essay is flagged for the teacher._

## Features

- **Rubric builder:** criteria with point values, level descriptors (for example "8-10: clear position argued throughout"), keywords and key points, and an optional model answer.
- **Three grading modes per rubric:**
  | Mode | How it scores | When to use it |
  | --- | --- | --- |
  | Marking scheme | Rule-based matching of keywords (`a\|b` alternatives) and key points. No AI. | Fact-heavy answers; when you need identical scores every time |
  | AI | An LLM grades against your level descriptors and must quote the essay as evidence | Argument, structure and reasoning that keywords can't capture |
  | Hybrid (default) | Both run side by side; large gaps between them are flagged | Most essays |
- **Teacher review:** override any criterion score, edit feedback, add a private note and approve. The original AI and scheme proposal is kept for audit.
- **Uploads:** PDF (text or scanned), JPG, PNG and TXT. Scanned pages go through Tesseract OCR.
- **Batch grading, analytics and CSV/Excel export,** including per-criterion AI pass scores, scheme scores and review status.

## Keeping AI grading fair

| Risk | Safeguard |
| --- | --- |
| Bias from who the student is | Names, admission and registration numbers, emails and phone numbers are redacted before the AI sees the text (`app/services/anonymizer.py`). Filenames are never sent. |
| The model invents its own standard | It is instructed to score only against the rubric's criteria and level descriptors, and to ignore dialect, OCR noise and length. |
| Unsupported or made-up scores | Every criterion score must quote the essay. Quotes are checked against the text, and any that can't be found are flagged. |
| One unlucky sample | Three independent passes, with criteria order shuffled to reduce position bias, combined by median. Passes that disagree by more than 20% of a criterion's points are flagged. |
| AI and teacher expectations diverge | In hybrid mode, a gap of more than 20% between the AI and the marking scheme is flagged. |
| Prompt injection inside an essay | The essay is passed as delimited data, and the model is told to ignore instructions inside it. |
| Over-reliance on automation | Flagged essays are marked **Needs review**. Nothing is final until a teacher approves it. |

These reduce bias but do not remove it. Treat AI scores as a draft for a teacher, not a final mark.

## Architecture

```mermaid
flowchart LR
  UI[React + Vite<br/>Vercel] -->|JWT, REST| API[FastAPI<br/>Render, Docker]
  API --> DB[(Postgres<br/>Neon)]
  API --> OCR[Tesseract / pypdf<br/>text extraction]
  API --> SCHEME[Marking-scheme scorer<br/>rule-based]
  API --> ANON[Anonymiser] --> LLM[LLM via OpenAI-compatible API<br/>Gemini in the live demo]
  SCHEME --> FLAGS{Disagreement<br/>and evidence checks}
  LLM --> FLAGS --> REVIEW[Teacher review<br/>and approval]
```

The live demo uses Google Gemini (`gemini-3.5-flash`, falling back to `gemini-3.5-flash-lite`) through its OpenAI-compatible endpoint.

**Stack:** FastAPI, SQLAlchemy, Pydantic, React 19, Vite, Tailwind CSS, Recharts, Tesseract OCR, pytest and GitHub Actions. The LLM call is plain HTTP against the OpenAI-compatible chat API, so Groq, Gemini, OpenRouter or a local model can be swapped in with environment variables.

**Design history:** v1 scored essays by sentence-embedding similarity (MiniLM) to a generic description of each criterion. That approach could not tell strong essays from weak ones and needed several GB of PyTorch, so v2 replaced it with the rubric-driven design above.

## Screenshots

| Rubric builder | Essays |
| --- | --- |
| ![Rubric builder](docs/screenshots/rubric-builder.png) | ![Essay list](docs/screenshots/essays.png) |
| **Dashboard** | **Analytics** |
| ![Dashboard](docs/screenshots/dashboard.png) | ![Analytics](docs/screenshots/analytics.png) |
| **Scheme-only grade** | |
| ![Essay graded by the marking scheme alone](docs/screenshots/essay-scheme.png) | |

## Run it locally

Requirements: Python 3.10+, Node 20+, and `tesseract-ocr` plus `poppler-utils` if you want OCR for scanned files.

```bash
# Backend
cd backend
python3 -m venv venv && . venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # add LLM_API_KEY for AI/hybrid modes (free key: aistudio.google.com/apikey)
python -m scripts.seed_demo     # optional: demo / demo1234 with a sample rubric and essays
uvicorn app.main:app --reload   # http://127.0.0.1:8000/docs

# Frontend (new terminal)
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

Without an API key, marking-scheme rubrics still work; AI and hybrid grading return a clear error.

```bash
cd backend && python -m pytest   # 20 tests; the AI is mocked, so no key is needed
```

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./essays.db` | Any SQLAlchemy URL; `postgres://` is accepted |
| `SECRET_KEY` | random per run | JWT signing key. **Set this in production.** |
| `CORS_ORIGINS` | localhost dev ports | Comma-separated frontend origins |
| `LLM_API_KEY` | (none) | API key for the grading model |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | Any OpenAI-compatible endpoint |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model id at that endpoint |
| `LLM_FALLBACK_MODEL` | (none) | Used on retries when the main model is overloaded or rate-limited |
| `AI_PASSES` | `3` | Independent AI passes per essay |
| `AI_PASS_CONCURRENCY` | `1` | Passes run at once (keep at 1 on free tiers with per-minute limits) |
| `DISAGREEMENT_THRESHOLD` | `0.2` | Share of a criterion's points that triggers a review flag |
| `AI_DAILY_LIMIT_PER_USER` | `30` | AI-graded essays per user per 24 h (protects a public demo's quota) |
| `VITE_API_URL` (frontend) | `http://127.0.0.1:8000/api` | Backend URL baked into the frontend build |

## Deploy (free tiers)

1. **Database:** create a free Postgres project on [Neon](https://neon.tech) and copy the connection string.
2. **Backend:** on [Render](https://render.com), choose New, then Blueprint, and pick this repo. `render.yaml` builds `backend/Dockerfile`. Fill in `DATABASE_URL`, `LLM_API_KEY` and `CORS_ORIGINS` (your Vercel URL). Then run `python -m scripts.seed_demo` once from the Render shell.
3. **Frontend:** on [Vercel](https://vercel.com), import the repo with root directory `frontend`, and set `VITE_API_URL=https://<your-render-service>.onrender.com/api`.

Render's free service sleeps after 15 minutes idle, so the first request can take up to a minute.

## Project structure

```
backend/
  app/
    api/routes/        auth, essays (upload, process, review, export), rubrics, batch, analytics
    services/          grading_service, ai_grader, scheme_grader, anonymizer, llm_client, ocr_service
    models/ schemas/   SQLAlchemy models and Pydantic schemas
  scripts/seed_demo.py
  tests/               pytest suite (AI mocked)
frontend/src/
  components/          rubrics (RubricForm), essays (EssayDetail with review panel), analytics, dashboard
.github/workflows/ci.yml   tests, lint, build and a Docker image smoke test
render.yaml                Render blueprint for the API
```
