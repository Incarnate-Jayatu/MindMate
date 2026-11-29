import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from . import auth, checks, judge, mastery as ms, practice, runner, topics, tutor
from .db import Base, engine, get_db, SessionLocal
from .models import (Account, Attempt, CodeAttempt, CodeQuestion, Concept, Mastery, Misconception, Question, User)
from .seed import seed

@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield

app = FastAPI(title="MindMate", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", *filter(None, os.getenv("CORS_ORIGINS", "").split(","))],
                   allow_methods=["*"], allow_headers=["*"])

# ---------------------------------------------------------------- models for requests
class UserIn(BaseModel):
    name: str
    topics: list[str] | None = None

class TopicsIn(BaseModel):
    topics: list[str]

class AttemptIn(BaseModel):
    user_id: int
    question_id: int
    choice: str

class ExplainIn(BaseModel):
    user_id: int
    question_id: int
    choice: str

class GoogleIn(BaseModel):
    credential: str

class CodeSubmitIn(BaseModel):
    user_id: int
    code_question_id: int
    code: str

class CodeRefIn(BaseModel):
    user_id: int
    code_question_id: int

# ---------------------------------------------------------------- helpers
def _public(q: Question):
    return {"id": q.id, "concept_id": q.concept_id, "difficulty": q.difficulty, "prompt": q.prompt,
            "options": [{"key": o["key"], "text": o["text"]} for o in q.options]}

def _public_code(q: CodeQuestion):
    return {"id": q.id, "concept_id": q.concept_id, "difficulty": q.difficulty, "title": q.title, "prompt": q.prompt,
            "starter": q.starter, "hint": q.hint, "total_tests": len(q.tests),
            "examples": [{"setup": s, "expr": e, "expected": x} for s, e, x in q.tests[:2]]}

def _iso(ts):
    return ts.isoformat() + ("" if ts.tzinfo else "Z")

def _mastery_row(db: Session, user_id: int, concept_id: str) -> Mastery:
    m = db.query(Mastery).filter_by(user_id=user_id, concept_id=concept_id).first()
    if not m:
        m = Mastery(user_id=user_id, concept_id=concept_id, score=0.5, attempts=0, status="unseen")
        db.add(m)
    return m

def _progress(db: Session, user_id: int, concept_id: str):
    """(different questions answered correctly in this topic, whether one of them was medium or hard).
    Multiple choice and code challenges count together; a solved code challenge is always hard."""
    rows = (db.query(Attempt.question_id, Question.difficulty).join(Question, Question.id == Attempt.question_id)
            .filter(Attempt.user_id == user_id, Question.concept_id == concept_id, Attempt.correct.is_(True)).distinct().all())
    code = (db.query(func.count(func.distinct(CodeAttempt.code_question_id)))
            .join(CodeQuestion, CodeQuestion.id == CodeAttempt.code_question_id)
            .filter(CodeAttempt.user_id == user_id, CodeQuestion.concept_id == concept_id, CodeAttempt.verdict == "accepted").scalar() or 0)
    return len(rows) + code, code > 0 or any(d >= 2 for _, d in rows)

def _me(db: Session, user_id: int) -> dict:
    u = db.get(User, user_id)
    acct = db.query(Account).filter_by(user_id=user_id).first()
    attempts = (db.query(func.count(Attempt.id)).filter(Attempt.user_id == user_id).scalar() or 0) + \
               (db.query(func.count(CodeAttempt.id)).filter(CodeAttempt.user_id == user_id).scalar() or 0)
    return {"id": u.id, "name": u.name, "email": acct.email if acct else None, "picture": acct.picture if acct else None,
            "kind": "google" if acct else "guest", "attempts": attempts}

# ---------------------------------------------------------------- sign in
@app.post("/users")
def create_guest(body: UserIn, db: Session = Depends(get_db)):
    """Starts an anonymous learner. The returned token keeps their progress in this browser."""
    if body.topics is not None:
        valid = {c.id for c in db.query(Concept)}
        if not body.topics or any(t not in valid for t in body.topics):
            raise HTTPException(422, "choose at least one valid topic")
    u = User(name=body.name)
    db.add(u); db.commit()
    if body.topics is not None:
        topics.set_selected(db, u.id, body.topics)
    return {"id": u.id, "name": u.name, "token": auth.make_token(u.id, "guest")}

@app.get("/auth/config")
def auth_config():
    return {"google_client_id": auth.google_client_id()}

@app.post("/auth/google")
def auth_google(body: GoogleIn, request: Request, db: Session = Depends(get_db)):
    claims = auth.verify_google(body.credential)
    sub = str(claims["sub"])
    name = (claims.get("name") or (claims.get("email") or "").split("@")[0] or "Learner")[:100]
    acct = db.query(Account).filter_by(google_sub=sub).first()
    if acct is None:
        uid = None
        current = auth.read_token(request)
        if current and current.get("kind") == "guest":  # keep the progress they made as a guest
            guest = db.get(User, current["uid"])
            if guest and not db.query(Account).filter_by(user_id=guest.id).first():
                uid = guest.id
        if uid is None:
            u = User(name=name)
            db.add(u); db.commit()
            uid = u.id
        acct = Account(google_sub=sub, user_id=uid)
        db.add(acct)
    acct.email, acct.name, acct.picture = claims.get("email", ""), name, claims.get("picture")
    db.get(User, acct.user_id).name = name
    db.commit()
    return {"token": auth.make_token(acct.user_id, "google"), "user": _me(db, acct.user_id)}

@app.get("/auth/me")
def auth_me(request: Request, db: Session = Depends(get_db)):
    claims = auth.current(request)
    if not db.get(User, claims["uid"]):
        raise HTTPException(401, "Please sign in again")
    return _me(db, claims["uid"])

# ---------------------------------------------------------------- topics
@app.get("/users/{user_id}/topics")
def get_topics(user_id: int, request: Request, db: Session = Depends(get_db)):
    auth.require(request, user_id)
    if not db.get(User, user_id):
        raise HTTPException(404, "user not found")
    sel = topics.selected_ids(db, user_id)
    return {"topics": sel if sel is not None else [c.id for c in db.query(Concept).order_by(Concept.id)]}

@app.put("/users/{user_id}/topics")
def put_topics(user_id: int, body: TopicsIn, request: Request, db: Session = Depends(get_db)):
    auth.require(request, user_id)
    if not db.get(User, user_id):
        raise HTTPException(404, "user not found")
    try:
        return {"topics": topics.set_selected(db, user_id, body.topics)}
    except ValueError:
        raise HTTPException(422, "choose at least one valid topic")

@app.get("/concepts")
def concepts(db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name, "prereqs": c.prereqs} for c in db.query(Concept)]

# ---------------------------------------------------------------- multiple choice
@app.get("/diagnostic")
def diagnostic(request: Request, user_id: int | None = None, level: str = "mixed", db: Session = Depends(get_db)):
    """The starting check for the learner's chosen topics: at least 3 questions, at the chosen level
    (mixed = a spread from easy to hard, or easy / medium / hard)."""
    if level not in checks.ALL_LEVELS:
        raise HTTPException(422, "level must be mixed, easy, medium or hard")
    if user_id:
        auth.require(request, user_id)
    sel = topics.selected_ids(db, user_id) if user_id else None
    return [_public(q) for q in checks.build_check(db, user_id, sel, level)]

@app.get("/questions")
def questions(concept_id: str, db: Session = Depends(get_db)):
    return [_public(q) for q in db.query(Question).filter_by(concept_id=concept_id).order_by(Question.difficulty)]

@app.post("/attempts")
def attempt(body: AttemptIn, request: Request, db: Session = Depends(get_db)):
    auth.require(request, body.user_id)
    q = db.get(Question, body.question_id)
    if not q or not db.get(User, body.user_id):
        raise HTTPException(404, "user or question not found")
    opt = next((o for o in q.options if o["key"] == body.choice), None)
    if not opt:
        raise HTTPException(422, "invalid choice")
    correct = body.choice == q.answer_key
    mid = None if correct else opt["misconception_id"]
    db.add(Attempt(user_id=body.user_id, question_id=q.id, choice=body.choice, correct=correct, misconception_id=mid))
    m = _mastery_row(db, body.user_id, q.concept_id)
    db.flush()
    ms.update(m, correct, *_progress(db, body.user_id, q.concept_id))
    db.commit()
    misc = db.get(Misconception, mid) if mid else None
    return {"correct": correct, "answer_key": q.answer_key,
            "misconception": {"id": misc.id, "description": misc.description} if misc else None,
            "mastery": {"concept_id": m.concept_id, "score": m.score, "status": m.status}}

@app.get("/map/{user_id}")
def knowledge_map(user_id: int, request: Request, db: Session = Depends(get_db)):
    auth.require(request, user_id)
    sel = topics.selected_ids(db, user_id)
    rows = {m.concept_id: m for m in db.query(Mastery).filter_by(user_id=user_id)}
    counts = dict(db.query(Attempt.misconception_id, func.count()).filter(
        Attempt.user_id == user_id, Attempt.misconception_id.isnot(None)).group_by(Attempt.misconception_id).all())
    out = []
    for c in db.query(Concept):
        m = rows.get(c.id)
        mids = [x.id for x in db.query(Misconception).filter_by(concept_id=c.id) if x.id in counts]
        out.append({"concept_id": c.id, "name": c.name, "prereqs": c.prereqs, "selected": sel is None or c.id in sel,
                    "score": m.score if m else 0.5, "attempts": m.attempts if m else 0,
                    "status": m.status if m else "unseen",
                    "misconceptions": {i: counts[i] for i in mids}})
    return out

@app.post("/tutor/explain")
def tutor_explain(body: ExplainIn, request: Request, db: Session = Depends(get_db)):
    auth.require(request, body.user_id)
    q = db.get(Question, body.question_id)
    if not q:
        raise HTTPException(404, "question not found")
    opt = next((o for o in q.options if o["key"] == body.choice), None)
    if not opt:
        raise HTTPException(422, "invalid choice")
    correct = next(o for o in q.options if o["key"] == q.answer_key)
    misc = db.get(Misconception, opt["misconception_id"]) if opt["misconception_id"] else None
    m = db.query(Mastery).filter_by(user_id=body.user_id, concept_id=q.concept_id).first()
    level = "beginner" if (not m or m.score < 0.5) else "intermediate"
    concept = db.get(Concept, q.concept_id)
    text, source, note = tutor.explain(concept.name, q.prompt, opt["text"], correct["text"],
                                       misc.description if misc else None, level)
    return {"explanation": text, "source": source, "note": note}

@app.get("/tutor/status")
def tutor_status():
    return tutor.status()

# ---------------------------------------------------------------- practice
@app.get("/practice/next")
def practice_next(request: Request, user_id: int, concept_id: str | None = None, skip: str = "", level: str = "auto", db: Session = Depends(get_db)):
    auth.require(request, user_id)
    if level not in ("auto", *checks.LEVELS):
        raise HTTPException(422, "level must be auto, easy, medium or hard")
    if not db.get(User, user_id):
        raise HTTPException(404, "user not found")
    skipped = [int(x) for x in skip.split(",") if x.strip().isdigit()]
    r = practice.pick(db, user_id, concept_id, skipped, None if level == "auto" else level)
    if r is None:
        return {"done": True}
    c, status, score, q = r
    head = {"done": False, "concept_id": c.id, "concept_name": c.name, "status": status, "score": score}
    if isinstance(q, CodeQuestion):
        return {**head, "kind": "code", "code_question": _public_code(q)}
    return {**head, "kind": "mcq", "question": _public(q)}

REASONS = {"weak": "Your weakest area", "unseen": "Not started yet", "learning": "Keep building it"}

@app.get("/insights/{user_id}")
def insights(user_id: int, request: Request, db: Session = Depends(get_db)):
    auth.require(request, user_id)
    if not db.get(User, user_id):
        raise HTTPException(404, "user not found")
    rec = None
    chosen = practice.choose_concept(db, user_id)
    if chosen:
        c, st, sc, open_ = chosen
        lowest = min(open_, key=lambda x: sc[x.id])
        reason = f"Prerequisite for {lowest.name}" if lowest.id != c.id else REASONS[st[c.id]]
        rec = {"concept_id": c.id, "name": c.name, "reason": reason}
    rows = (db.query(Attempt.misconception_id, func.count(), func.max(Attempt.ts))
            .filter(Attempt.user_id == user_id, Attempt.misconception_id.isnot(None))
            .group_by(Attempt.misconception_id).all())
    info = {x.id: x for x in db.query(Misconception)}
    items = [{"id": mid, "concept_id": info[mid].concept_id, "description": info[mid].description,
              "count": n, "last_seen": str(ts)} for mid, n, ts in rows]
    items.sort(key=lambda x: -x["count"])
    return {"recommended": rec, "misconceptions": items}

# ---------------------------------------------------------------- history
@app.get("/history/{user_id}")
def history(user_id: int, request: Request, db: Session = Depends(get_db)):
    auth.require(request, user_id)
    names = {c.id: c.name for c in db.query(Concept)}
    misc = {m.id: m.description for m in db.query(Misconception)}
    items = []
    for a, q in (db.query(Attempt, Question).join(Question, Question.id == Attempt.question_id)
                 .filter(Attempt.user_id == user_id).order_by(Attempt.ts.desc()).limit(40)):
        items.append({"kind": "mcq", "ts": _iso(a.ts), "concept_id": q.concept_id, "concept": names.get(q.concept_id, q.concept_id),
                      "title": q.prompt[:140], "correct": a.correct, "misconception": misc.get(a.misconception_id)})
    for a, q in (db.query(CodeAttempt, CodeQuestion).join(CodeQuestion, CodeQuestion.id == CodeAttempt.code_question_id)
                 .filter(CodeAttempt.user_id == user_id).order_by(CodeAttempt.ts.desc()).limit(40)):
        items.append({"kind": "code", "ts": _iso(a.ts), "concept_id": q.concept_id, "concept": names.get(q.concept_id, q.concept_id),
                      "title": q.title, "correct": a.verdict == "accepted", "verdict": a.verdict, "passed": a.passed, "total": a.total,
                      "misconception": None})
    items.sort(key=lambda x: x["ts"], reverse=True)

    mcq_total = db.query(func.count(Attempt.id)).filter(Attempt.user_id == user_id).scalar() or 0
    mcq_right = db.query(func.count(Attempt.id)).filter(Attempt.user_id == user_id, Attempt.correct.is_(True)).scalar() or 0
    code_runs = db.query(func.count(CodeAttempt.id)).filter(CodeAttempt.user_id == user_id).scalar() or 0
    code_solved = (db.query(func.count(func.distinct(CodeAttempt.code_question_id)))
                   .filter(CodeAttempt.user_id == user_id, CodeAttempt.verdict == "accepted").scalar() or 0)
    days = {str(a.ts)[:10] for a in db.query(Attempt).filter(Attempt.user_id == user_id)} | \
           {str(a.ts)[:10] for a in db.query(CodeAttempt).filter(CodeAttempt.user_id == user_id)}
    per_topic = {}
    for concept_id, total, right in (db.query(Question.concept_id, func.count(Attempt.id), func.sum(case((Attempt.correct.is_(True), 1), else_=0)))
                                     .join(Attempt, Attempt.question_id == Question.id)
                                     .filter(Attempt.user_id == user_id).group_by(Question.concept_id)):
        per_topic[concept_id] = {"concept_id": concept_id, "name": names.get(concept_id, concept_id), "attempts": total, "correct": int(right or 0)}
    return {"summary": {"attempts": mcq_total, "correct": mcq_right,
                        "accuracy": round(100 * mcq_right / mcq_total) if mcq_total else None,
                        "code_runs": code_runs, "code_solved": code_solved, "active_days": len(days)},
            "by_topic": sorted(per_topic.values(), key=lambda x: -x["attempts"]),
            "recent": items[:30]}

# ---------------------------------------------------------------- code questions
_recent_runs: dict[int, list[float]] = {}

def _throttle(user_id: int):
    """Keeps one learner from flooding the code runner (in memory, per server process)."""
    gap = float(os.getenv("CODE_MIN_GAP", "3"))
    per_hour = int(os.getenv("CODE_MAX_PER_HOUR", "60"))
    now = time.time()
    recent = [t for t in _recent_runs.get(user_id, []) if now - t < 3600]
    if recent and now - recent[-1] < gap:
        raise HTTPException(429, "Give it a few seconds before running again.")
    if len(recent) >= per_hour:
        raise HTTPException(429, "That is a lot of runs for one hour. Take a short break.")
    recent.append(now)
    _recent_runs[user_id] = recent

def _failed_runs(db: Session, user_id: int, code_question_id: int) -> int:
    return (db.query(func.count(CodeAttempt.id)).filter(CodeAttempt.user_id == user_id, CodeAttempt.code_question_id == code_question_id,
                                                        CodeAttempt.verdict != "accepted").scalar() or 0)

@app.get("/code/status")
def code_status():
    return {"enabled": runner.enabled(), "provider": runner.provider()}

@app.get("/code/selftest")
def code_selftest(request: Request):
    """Runs a tiny program through the code runner so you can check it works after deploying."""
    claims = auth.current(request)
    _throttle(claims["uid"])
    res = runner.run_cpp('#include <iostream>\nint main() { std::cout << 42; }\n')
    return {"ok": res.status == "ok" and res.stdout.strip() == "42", "provider": runner.provider(), "status": res.status, "message": res.message}

@app.get("/code/next")
def code_next(request: Request, user_id: int, concept_id: str, skip: str = "", db: Session = Depends(get_db)):
    auth.require(request, user_id)
    if not runner.enabled():
        return {"enabled": False, "code_question": None}
    skipped = [int(x) for x in skip.split(",") if x.strip().isdigit()]
    q = practice.next_code_question(db, user_id, concept_id, skipped)
    return {"enabled": True, "code_question": _public_code(q) if q else None}

@app.post("/code/submit")
def code_submit(body: CodeSubmitIn, request: Request, db: Session = Depends(get_db)):
    auth.require(request, body.user_id)
    cq = db.get(CodeQuestion, body.code_question_id)
    if not cq:
        raise HTTPException(404, "code question not found")
    if not runner.enabled():
        raise HTTPException(503, "Code questions are switched off on this server")
    _throttle(body.user_id)
    already = cq.id in practice.solved_code_ids(db, body.user_id)
    result = judge.grade(cq, body.code)
    mastery = None
    if result["verdict"] in ("accepted", "wrong_answer", "compile_error", "runtime_error", "time_limit"):
        db.add(CodeAttempt(user_id=body.user_id, code_question_id=cq.id, code=body.code[:judge.MAX_CODE], verdict=result["verdict"],
                           passed=result["passed"], total=result["total"]))
        db.flush()
        if result["verdict"] == "accepted" and not already:  # solving it counts once, like a correct answer
            m = _mastery_row(db, body.user_id, cq.concept_id)
            db.flush()
            ms.update(m, True, *_progress(db, body.user_id, cq.concept_id))
            mastery = {"concept_id": m.concept_id, "score": m.score, "status": m.status}
        db.commit()
    solved = already or result["verdict"] == "accepted"
    return {**result, "solved": solved, "mastery": mastery,
            "can_show_solution": solved or _failed_runs(db, body.user_id, cq.id) >= 3}

@app.post("/code/solution")
def code_solution(body: CodeRefIn, request: Request, db: Session = Depends(get_db)):
    auth.require(request, body.user_id)
    cq = db.get(CodeQuestion, body.code_question_id)
    if not cq:
        raise HTTPException(404, "code question not found")
    if cq.id not in practice.solved_code_ids(db, body.user_id) and _failed_runs(db, body.user_id, cq.id) < 3:
        raise HTTPException(403, "Try a few more times first. The solution unlocks after three runs.")
    return {"solution": cq.solution}

@app.get("/health")
def health():
    return {"ok": True}
