# Skills Hire — take-home assignment

A small hiring platform: jobs are defined as a **skills profile**, an AI generates interview questions for those skills, a candidate records spoken answers from a one-time link, and the recruiter sees scores plus transcripts.

Built for the IITM Pravartak Full Stack Developer take-home (parts 1–5).

## How to run

You need Python 3.11+ and Node 18+. No paid API key is required for the default (fake) AI and speech-to-text.

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
copy ..\.env.example .env   # Windows: copy
# or: cp ../.env.example .env

uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

Demo recruiter (created on first start):

- email: `recruiter@example.com`
- password: `password123`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### Optional: real OpenAI

Put `OPENAI_API_KEY` in `backend/.env`. Question generation, scoring, and Whisper transcription then use OpenAI. Without a key, LangChain/LangGraph still run, but the model is a local fake that returns structured JSON.

## What is implemented

1. Recruiter login, create a job from `skills_seed.json` (the provided catalog: `version`, `dimensions`, `skills`). Each selected skill has a required rating 1–5.
2. `POST /jobs/{id}/interview` generates **5 questions once**, each tied to a skill id, and returns a shareable token link.
3. Candidate opens `/interview/{token}` with **no account**. One question at a time, browser recording (or typed fallback). Audio is stored on disk. Token expires in **72 hours**, cannot be reused after the interview is completed, and cannot read other interviews.
4. Scoring: 1–5 per tested skill, Fit Score High / Medium / Low, 3-line summary. Skill scores are grounded in the transcript; each score stores a short evidence quote.
5. Recruiter UI: job list, interviews with status, detail page with fit score, skill ratings, summary, transcripts, and audio playback.

## Fit Score (High / Medium / Low)

After each tested skill has a candidate rating 1–5:

- For every skill, `coverage = candidate_rating / required_rating` (capped at 1.0).
- `average_coverage` is the mean of those values.
- **High** — `average_coverage >= 0.85` and no skill is more than 2 points below the required rating.
- **Medium** — `average_coverage >= 0.60`.
- **Low** — anything else.

Empty, silent, or off-topic answers are scored **1**, with evidence noting that nothing relevant was said. That pulls the fit score down on purpose.

## Design notes (short)

- SQLite so the project runs on a laptop with one command.
- Audio files live in `backend/uploads/audio/` (not in the database).
- AI is behind `app/services/ai` so the fake and OpenAI paths share the same Pydantic shapes.
- Closing the tab after question 2 is recoverable: answers are saved per question; the token stays valid until expiry or completion.

## What I would do next (not blocking)

- Object storage and background transcription instead of writing files in the request.
- Recruiter signup / multiple orgs (this demo uses one seeded user).
- Real-time upload progress and retry UI for a failed chunked upload.

## API (recruiter, JWT)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/auth/login` | `{ "email", "password" }` |
| GET | `/skills` | Seed skill catalog |
| GET/POST | `/jobs` | List / create jobs |
| GET | `/jobs/{id}` | Job + interviews |
| POST | `/jobs/{id}/interview` | Generate questions + candidate link |
| GET | `/interviews/{id}` | Scores, transcripts, audio URLs |

## API (candidate, token only)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/candidate/{token}` | Questions + which are already answered |
| POST | `/candidate/{token}/questions/{question_id}/answer` | Upload `audio` file or `text` |
| POST | `/candidate/{token}/complete` | Score and lock the interview |
