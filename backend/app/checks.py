"""Builds the starting check: always at least MIN_CHECK_QUESTIONS, at the difficulty the learner asked for."""
from . import variants
from .models import Attempt, Concept, Question
from .seed import CONCEPTS

MIN_CHECK_QUESTIONS = 3
LEVELS = {"easy": 1, "medium": 2, "hard": 3}
ALL_LEVELS = ("mixed", *LEVELS)
_ORDER = {c[0]: i for i, c in enumerate(CONCEPTS)}

def spread(m: int) -> list[int]:
    """Difficulties for m questions on one topic when the learner chose "mixed": easy to hard."""
    base = {1: [2], 2: [1, 3], 3: [1, 2, 3]}
    if m in base:
        return base[m]
    return [(1, 2, 3)[k % 3] for k in range(m)]

def plan(n_topics: int, level: str) -> int:
    return max(MIN_CHECK_QUESTIONS, n_topics)

def _pick(db, concept_id: str, difficulty: int, attempted: set, used: set):
    """A question this learner has not seen yet; a fresh variant is generated when the bank is used up."""
    bank = (db.query(Question).filter_by(concept_id=concept_id, difficulty=difficulty).order_by(Question.id).all())
    for q in bank:
        if q.id not in used and q.id not in attempted:
            return q
    made = variants.generate(db, concept_id, difficulty)
    if made:
        return made
    for q in bank:  # nothing new is possible: repeat rather than fail
        if q.id not in used:
            return q
    return bank[0] if bank else None

def build_check(db, user_id, chosen_ids, level: str):
    """chosen_ids None means every topic. Returns a list of Question rows in the order they should be asked."""
    concepts = sorted((c for c in db.query(Concept) if chosen_ids is None or c.id in chosen_ids),
                      key=lambda c: _ORDER.get(c.id, 99))
    if not concepts:
        return []
    attempted = {qid for (qid,) in db.query(Attempt.question_id).filter(Attempt.user_id == user_id)} if user_id else set()
    total = plan(len(concepts), level)
    base, extra = divmod(total, len(concepts))
    used, per_topic = set(), []
    for idx, c in enumerate(concepts):
        m = base + (1 if idx < extra else 0)
        difficulties = [LEVELS[level]] * m if level in LEVELS else spread(m)
        picks = []
        for d in difficulties:
            q = _pick(db, c.id, d, attempted, used)
            if q:
                used.add(q.id)
                picks.append(q)
        per_topic.append(picks)
    ordered = []
    for r in range(max((len(p) for p in per_topic), default=0)):  # one from each topic, then the next round
        ordered += [p[r] for p in per_topic if r < len(p)]
    return ordered
