<p align="center"><img src="frontend/public/logo-wordmark.png" alt="MindMate" width="360"></p>

# MindMate: Your Personal AI Programming Tutor

[![CI](https://github.com/Incarnate-Jayatu/MindMate/actions/workflows/ci.yml/badge.svg)](https://github.com/Incarnate-Jayatu/MindMate/actions/workflows/ci.yml)

MindMate helps college students learn C++ and Data Structures & Algorithms by finding **why** they get things wrong, not just whether they did. Instead of handing everyone the same content, it diagnoses each learner's misconceptions, teaches around them, and checks that the understanding is real.

```mermaid
flowchart LR
    A[Assess] --> B[Identify misconception]
    B --> C[Teach]
    C --> D[Practice]
    D --> E{Mastery verified?}
    E -->|not yet| B
    E -->|yes| F[Next topic]
```

## Deployed website

- **Frontend:** [MindMate](https://mindmate-69uu.onrender.com/)

## Deployment

### Wake up the backend before using the website

The backend is hosted on Render and may go to sleep when inactive. Before starting a session, open the health-check URL below in your browser and wait for it to respond. This wakes up the backend service.

- **Backend health check:** [https://mindmate-69uu.onrender.com/health](https://mindmate-69uu.onrender.com/health)

- **Database:** Supabase (use the *Session pooler* connection string).
- **Backend:** Render web service. Root directory `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set `DATABASE_URL`, and optionally `GROQ_API_KEY`.
- **Frontend:** Vercel. Root directory `frontend`, and set `VITE_API_URL` to the Render address. Then add the Vercel address to `CORS_ORIGINS` on Render.

## Features

| Feature | How it works |
|---|---|
| **Sign in and history** | Sign in with Google (or use a guest session). Progress, topics and every answer are saved to your account, so you can continue on any device and review your history. Guest progress moves into your account when you sign in. |
| **Code challenges** | 24 write-the-function questions, two per topic, graded by compiling and running your C++ against hidden tests. They appear in practice once a topic reaches the hardest level, or on demand from the knowledge map. |
| **Choose your topics** | Pick which of the 12 topics to practice, on the start page or later under *My topics*. The diagnostic, practice and recommendations only use your choice, and your progress on other topics is kept. |
| **Skill diagnosis** | A short check sets the starting knowledge map. It has one question per chosen topic and **always at least 3 questions**, so even a single topic gets a meaningful check. Retaking it gives questions you have not seen. |
| **Difficulty levels** | Choose *Mixed* (easy to hard), *Easy*, *Medium* or *Hard* for the check and for practice. Mixed practice adapts to your score. A topic only counts as mastered after a medium or hard success, so easy questions alone cannot finish it. |
| **Misconception detection** | Every wrong option maps to a named misunderstanding (e.g. `arr-off-by-one`, `rec-no-base`). 49 are tracked today. |
| **Adaptive tutor** | A wrong answer gets a short explanation aimed at the diagnosed misconception. Uses an LLM when an API key is set, and a built-in fallback otherwise. |
| **Adaptive practice** | The next question comes from the weakest concept (weak prerequisites first), with difficulty matched to the learner's score. |
| **Mastery verification** | "Mastered" needs a score of at least 75% **and** at least 3 *different* questions answered correctly. Repeating one question cannot fake it. |
| **Endless fresh questions** | When the bank runs out, new variants are generated from templates with computed answers (no AI needed). |
| **Knowledge map** | A prerequisite graph colored by status, a "learn next" recommendation, and a misconception history. |

**Current topics (12):** arrays, loops, recursion, strings, stacks, queues, linked lists, doubly linked lists, binary search trees, searching, sorting and bit manipulation (81 multiple-choice questions plus generated variants, and 24 code challenges). Prerequisites are shown on the knowledge map, for example queues build on stacks and binary search trees build on recursion and linked lists. A prerequisite you did not choose never blocks practice.

## Tech stack

- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy
- **Database:** SQLite locally, PostgreSQL (e.g. Supabase) in production
- **AI (optional):** Groq (GPT-OSS) or Anthropic Claude for personalized explanations

## Project structure

```
mindmate/
├── backend/
│   ├── app/
│   │   ├── main.py       # API endpoints
│   │   ├── models.py     # database tables
│   │   ├── topics.py     # which topics a learner chose
│   │   ├── seed.py       # concepts, misconceptions, question bank
│   │   ├── mastery.py    # scoring and mastery rules
│   │   ├── practice.py   # next-question selection
│   │   ├── variants.py   # question generator (36 templates)
│   │   └── tutor.py      # LLM explanations with fallback
│   ├── tools/            # verify_answers.py: checks answers with a real C++ compiler
│   └── tests/
├── frontend/
│   └── src/              # App.jsx (quiz, practice), KnowledgeMap.jsx
└── .github/workflows/ci.yml
```

## Getting started

**Requirements:** Python 3.12+ and Node.js 22.22.2+.

Open two terminals.

```bash
# Terminal 1: backend  (API docs at http://127.0.0.1:8000/docs)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

```bash
# Terminal 2: frontend  (app at http://localhost:5173)
cd frontend
npm install
npm run dev
```

The database file and starter questions are created automatically on first run.

### Optional: AI tutor

Without a key, wrong answers get a simple built-in explanation. For AI explanations:

1. Create a free API key at [console.groq.com/keys](https://console.groq.com/keys).
2. Copy `backend/.env.example` to `backend/.env` and set `GROQ_API_KEY=your-key`.
3. Restart the backend.

Anthropic also works: set `ANTHROPIC_API_KEY` instead. If both are set, Groq is used.

**Keep keys secret.** Never put a key in code or commit `.env` (it is already in `.gitignore`). On a host like Render, add the key as an environment variable in the dashboard. CI fails the build if a key-like string is found in the repo.

## Configuration

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | backend | Database address. Defaults to local SQLite. Postgres URLs work as given. |
| `GROQ_API_KEY` | backend | Enables AI explanations via Groq (optional). |
| `GROQ_MODEL` | backend | Model override (default `openai/gpt-oss-120b`; `openai/gpt-oss-20b` is tried automatically if it is retired). |
| `ANTHROPIC_API_KEY` | backend | Alternative AI provider (optional). |
| `GOOGLE_CLIENT_ID` | backend | Enables Google sign-in (see below). Without it the app runs in guest mode only. |
| `SESSION_SECRET` | backend | Long random text used to sign login sessions. **Required in production**, otherwise everyone is signed out whenever the server restarts. |
| `RUNNER` | backend | Where code challenges run: `judge0` (default, public Judge0 service), `local` (g++ on this machine, development only) or `off`. |
| `JUDGE0_URL` / `JUDGE0_KEY` | backend | Use your own Judge0 server instead of the public one (key only if it needs a token). |
| `CORS_ORIGINS` | backend | Comma-separated frontend addresses allowed to call the API in production. |
| `VITE_API_URL` | frontend | Backend address (default `http://127.0.0.1:8000`). Set at build time. |

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/users` | Start a guest learner (optionally with the chosen `topics`); returns a session token |
| GET | `/auth/config` | Public Google client id (or null) |
| POST | `/auth/google` | Exchange a Google sign-in for a MindMate session; a guest session is merged into the account |
| GET | `/auth/me` | Who is signed in |
| GET | `/history/{user_id}` | Summary, per-topic results and recent activity |
| GET | `/code/status` | Whether code challenges are on |
| GET | `/code/next?user_id=&concept_id=` | Next unsolved code challenge for a topic |
| POST | `/code/submit` | Run the learner's code against the hidden tests |
| POST | `/code/solution` | Reference solution (unlocks after three runs or a solve) |
| GET | `/code/selftest` | Runs a tiny program through the code runner to check the setup |
| GET / PUT | `/users/{user_id}/topics` | Read or change the learner's chosen topics |
| GET | `/concepts` | List concepts and prerequisites |
| GET | `/diagnostic?user_id=&level=` | The check: one question per chosen topic, at least 3 in total. `level` is `mixed` (default), `easy`, `medium` or `hard` |
| GET | `/questions?concept_id=` | All questions for a concept |
| POST | `/attempts` | Grade an answer, detect the misconception, update mastery |
| POST | `/tutor/explain` | Explanation for a wrong answer |
| GET | `/practice/next?user_id=&concept_id=&level=` | Next question (concept optional). `level` is `auto` (adapts to the score, default), `easy`, `medium` or `hard` |
| GET | `/map/{user_id}` | Per-concept score, status and whether it is chosen |
| GET | `/insights/{user_id}` | "Learn next" recommendation and misconception history |
| GET | `/health` | Health check |

Everything that touches a learner's data needs the session token (`Authorization: Bearer ...`) and only works for that learner's own id. Interactive docs are served at `/docs`.

## Google sign-in setup

1. In the [Google Cloud console](https://console.cloud.google.com/) create a project, then open **Google Auth Platform**. Under *Branding* fill in the app name and your email (the logo to upload is `frontend/public/logo-120.png`), choose *External* as the audience, and under *Audience* set the app to **In production** so anyone can sign in (the basic profile permissions need no review).
2. Open **Clients → Create client → Web application**. Under *Authorized JavaScript origins* add your site (for example `https://your-app.vercel.app`) and `http://localhost:5173` for local use. No redirect URI is needed.
3. Copy the **Client ID** into the backend environment variable `GOOGLE_CLIENT_ID`, and set `SESSION_SECRET` to a long random text (`python -c "import secrets; print(secrets.token_hex(32))"`).
4. Restart the backend. The frontend reads the client id from `/auth/config`, so it needs no extra setting.

## Code challenges and the runner

Learner code is never run on the MindMate server. It is sent to a code-execution service: the public [Judge0 CE](https://github.com/judge0/judge0) instance by default (free, shared, fair-use limits), or your own Judge0 server through `JUDGE0_URL`. Each submission is one request: the learner's function is wrapped in a harness that runs every hidden test and prints the results, and the server compares them with the expected answers.

After deploying, open `/code/selftest` while signed in (or check `/code/status`) to confirm the runner works. Set `RUNNER=off` to hide code challenges entirely. `RUNNER=local` compiles with g++ on the same machine and is **not a secure sandbox**: use it only for development.

## How mastery works

- Each concept starts at a score of 0.5. Every answer moves it: `score = 0.7 × score + 0.3 × (1 if correct else 0)`.
- Status is `weak` (below 40%), `learning`, or `mastered` (at least 75%, at least 3 distinct correct questions with at least one of them medium or hard, code challenges included). Solving a code challenge counts once, like a correct answer; failed runs never lower the score.
- Generated variants have computed answers. Every stored answer and template was cross-checked by compiling and running the C++ with `g++` (340 programs, no mismatches).

## Testing

```bash
cd backend && pytest
cd frontend && npm test && npm run build
cd backend && python tools/verify_answers.py   # optional, needs g++: checks every answer and every code challenge
```

GitHub Actions runs both on every push.

## Roadmap

- [ ] More concepts: functions, hash maps, heaps, graphs, dynamic programming
- [x] Write-the-code questions graded by a sandboxed C++ runner
- [x] User accounts and saved progress across devices
- [ ] Spaced repetition for mastered concepts
- [ ] AI-generated question variants, validated by code execution

## Author
 - Jayatu Bhattad ([@Incarnate-Jayatu](https://github.com/Incarnate-Jayatu)).
 - Manali Deshpande ([@Manali0128](https://github.com/Manali0128)).
 - Asmi Deshpande ([@asmideshpande307-commits](https://github.com/asmideshpande307-commits)).

## © Copyright

Copyright © 2026 Jayatu Bhattad, Manali Deshpande, and Asmi Deshpande. All Rights Reserved.

