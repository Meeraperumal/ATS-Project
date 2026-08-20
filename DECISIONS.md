# Decisions

## SQLite instead of Postgres

The assignment must run on a laptop from the README. SQLite avoids Docker and a running database. Tables are still relational (jobs, job_skills, interviews, questions, answers, skill_scores) so moving to Postgres later is a connection-string change, not a redesign.

## Interview tokens: 72 hours, resume until complete, then lock

The link is a random UUID stored only on that interview row. Endpoints look up by token and never take a job or interview id from the candidate. The link expires after 72 hours (enough time to send by email). “Use once” means **one completed interview**, not one HTTP request: if the candidate closes the tab after question 2, they can reopen the same link and continue. After complete, the token returns 410. That matches the “stranger on the internet” rule without punishing a dropped session.

## Fake LLM behind the same LangChain / LangGraph graphs

Question generation is an LCEL chain with a Pydantic parser (structured output). Scoring is a LangGraph: score each skill from the transcript → compute fit from ratings vs required → write a 3-line summary. If `OPENAI_API_KEY` is missing, a deterministic chat model still goes through those graphs so the design is visible without an API bill. If the model returns invalid JSON, we retry once, then fall back to template questions / conservative scores of 1 so the product does not crash.

## Audio on local disk, transcription in the request

No S3 in a take-home. Files are `{interview_id}/{question_id}` under `uploads/audio`. Recruiter audio URLs require login; the candidate token cannot list other people’s files. A typed answer is allowed if the browser cannot record, so scoring still has a transcript.

## What I would do differently with more time

Run transcription and scoring as a background job (the HTTP request should only accept the file). Add a second, cheaper model pass that checks “did this transcript even address the skill?” before assigning 2+. I had not used LangGraph in production before; the confusing part was keeping **deterministic** fit-score rules in a graph node instead of stuffing High/Medium/Low into one giant prompt — the graph makes that split obvious.
