ALPHA = 0.3  # weight of the latest attempt
VERIFY_MIN = 3  # distinct questions answered correctly before "mastered"

def status(score: float, attempts: int, distinct_correct: int = 0, has_hard: bool = True) -> str:
    """has_hard: at least one correct answer at medium or hard level (a code challenge counts), so easy
    questions alone can never make a topic "mastered"."""
    if attempts == 0:
        return "unseen"
    if score >= 0.75 and distinct_correct >= VERIFY_MIN and has_hard:
        return "mastered"
    if score < 0.4:
        return "weak"
    return "learning"

def update(m, correct: bool, distinct_correct: int = 0, has_hard: bool = True) -> None:
    m.score = round((1 - ALPHA) * m.score + ALPHA * (1.0 if correct else 0.0), 4)
    m.attempts += 1
    m.status = status(m.score, m.attempts, distinct_correct, has_hard)
