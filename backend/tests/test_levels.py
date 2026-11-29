import pytest
from fastapi.testclient import TestClient

from app import checks
from app.main import app
from tests.helpers import make_user
from tests.test_practice import _answer, _choice

def _check(c, uid, level="mixed"):
    r = c.get(f"/diagnostic?user_id={uid}&level={level}")
    assert r.status_code == 200
    return r.json()

# ------------------------------------------------------------------ how many questions
def test_one_topic_still_gets_at_least_three_questions():
    with TestClient(app) as c:
        uid = make_user(c, "One", topics=["arrays"])
        q = _check(c, uid)
        assert len(q) == 3 and {x["concept_id"] for x in q} == {"arrays"}
        assert len({x["id"] for x in q}) == 3                      # three different questions
        assert [x["difficulty"] for x in q] == [1, 2, 3]            # mixed = easy to hard

def test_check_size_is_three_or_one_per_topic_whichever_is_more():
    with TestClient(app) as c:
        for chosen, expected in [(["arrays"], 3), (["arrays", "loops"], 3), (["arrays", "loops", "bits"], 3),
                                 (["arrays", "loops", "bits", "dll"], 4), (["arrays", "loops", "bits", "dll", "bst", "stacks", "queues"], 7)]:
            uid = make_user(c, "N", topics=chosen)
            q = _check(c, uid)
            assert len(q) == expected and {x["concept_id"] for x in q} == set(chosen), chosen
        assert len(c.get("/diagnostic").json()) == 12              # no learner given: every topic, one each

def test_two_topics_share_the_three_questions_and_each_appears():
    with TestClient(app) as c:
        uid = make_user(c, "Two", topics=["arrays", "sorting"])
        q = _check(c, uid)
        assert sorted(x["concept_id"] for x in q) == ["arrays", "arrays", "sorting"]

# ------------------------------------------------------------------ difficulty
@pytest.mark.parametrize("level,d", [("easy", 1), ("medium", 2), ("hard", 3)])
def test_chosen_level_sets_every_question_difficulty(level, d):
    with TestClient(app) as c:
        uid = make_user(c, "L", topics=["loops"])
        q = _check(c, uid, level)
        assert len(q) == 3 and {x["difficulty"] for x in q} == {d} and len({x["id"] for x in q}) == 3

def test_bad_level_is_rejected():
    with TestClient(app) as c:
        uid = make_user(c, "B")
        assert c.get(f"/diagnostic?user_id={uid}&level=extreme").status_code == 422
        assert c.get(f"/practice/next?user_id={uid}&level=extreme").status_code == 422

def test_a_retake_gives_new_questions_and_never_runs_out():
    with TestClient(app) as c:
        uid = make_user(c, "Retake", topics=["dll"])                # only 2 hand-written easy questions exist
        seen = set()
        for _ in range(3):
            q = _check(c, uid, "easy")
            assert len(q) == 3 and not ({x["id"] for x in q} & seen)
            for x in q:
                assert len(x["options"]) == 4
                _answer(c, uid, x["id"], False)
            seen |= {x["id"] for x in q}
        assert len(seen) == 9

def test_a_check_is_stable_until_it_is_answered():
    with TestClient(app) as c:
        uid = make_user(c, "Same", topics=["bits"])
        a, b = _check(c, uid), _check(c, uid)
        assert [x["id"] for x in a] == [x["id"] for x in b]

# ------------------------------------------------------------------ practice level
def test_practice_level_is_respected():
    with TestClient(app) as c:
        uid = make_user(c, "P", topics=["arrays"])
        for level, d in [("easy", 1), ("medium", 2), ("hard", 3)]:
            for _ in range(4):                                       # more than the hand-written questions at some levels
                r = c.get(f"/practice/next?user_id={uid}&level={level}").json()
                assert r["kind"] == "mcq" and r["question"]["difficulty"] == d, level
                _answer(c, uid, r["question"]["id"], False)

def test_hard_practice_offers_code_when_the_runner_is_on(monkeypatch):
    monkeypatch.setenv("RUNNER", "local")
    with TestClient(app) as c:
        uid = make_user(c, "H", topics=["loops"])
        assert c.get(f"/practice/next?user_id={uid}&level=hard").json()["kind"] == "code"
        assert c.get(f"/practice/next?user_id={uid}&level=easy").json()["kind"] == "mcq"

# ------------------------------------------------------------------ mastery
def _bank(c, concept, difficulty):
    return [q for q in c.get(f"/questions?concept_id={concept}").json() if q["difficulty"] == difficulty]

def test_easy_questions_alone_never_make_a_topic_mastered():
    with TestClient(app) as c:
        uid = make_user(c, "Easy", topics=["arrays"])
        for q in _bank(c, "arrays", 1):
            r = _answer(c, uid, q["id"], True)
        assert r["mastery"]["score"] > 0.75
        assert r["mastery"]["status"] == "learning"                  # high score, three correct, but nothing above easy
        medium = _bank(c, "arrays", 2)[0]
        assert _answer(c, uid, medium["id"], True)["mastery"]["status"] == "mastered"
