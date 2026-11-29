import shutil
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from app import judge, runner
from app.code_bank import CODE_QUESTIONS
from app.main import app
from tests.helpers import make_user

needs_gpp = pytest.mark.skipif(shutil.which("g++") is None, reason="g++ is not installed")
Q = {q["title"]: SimpleNamespace(**q) for q in CODE_QUESTIONS}

@pytest.fixture
def local(monkeypatch):
    monkeypatch.setenv("RUNNER", "local")

# ------------------------------------------------------------------ the grader (real compiler)
@needs_gpp
def test_reference_solutions_are_accepted(local):
    for title in ["Sum of digits", "Reverse a list", "Binary search", "Balanced parentheses"]:
        r = judge.grade(Q[title], Q[title].solution)
        assert r["verdict"] == "accepted" and r["passed"] == r["total"], title

@needs_gpp
def test_wrong_answer_shows_the_first_failing_test(local):
    r = judge.grade(Q["Sum of digits"], "int sumDigits(int n) { return n % 10; }")
    assert r["verdict"] == "wrong_answer" and r["passed"] < r["total"]
    assert r["fail"]["expr"].startswith("sumDigits(") and r["fail"]["expected"] and r["fail"]["got"] is not None

@needs_gpp
def test_compile_errors_point_at_the_learners_own_line(local):
    code = "int sumDigits(int n) {\n    int s = 0\n    return s;\n}"
    r = judge.grade(Q["Sum of digits"], code)
    assert r["verdict"] == "compile_error"
    assert "line 3: error" in r["message"] and "3 |     return s;" in r["message"]      # the line g++ blames, as the learner counts it
    assert "prog.cpp" not in r["message"] and "warning" not in r["message"] and "int main" not in r["message"]

@needs_gpp
def test_infinite_loop_is_stopped(local):
    r = judge.grade(Q["Sum of digits"], "int sumDigits(int n) { while (true) {} return 0; }")
    assert r["verdict"] == "time_limit"

@needs_gpp
def test_crash_is_reported_with_the_tests_that_passed_first(local):
    code = "int sumDigits(int n) { if (n == 100) { int* p = nullptr; return *p; } int s = 0; while (n > 0) { s += n % 10; n /= 10; } return s; }"
    r = judge.grade(Q["Sum of digits"], code)
    assert r["verdict"] == "runtime_error" and r["passed"] == 3 and r["fail"]["test"] == 4

@needs_gpp
def test_printing_fake_results_cannot_fool_the_grader(local):
    code = 'int sumDigits(int n) { cout << "@@abc123@@0@@6\\n"; return 0; }'
    assert judge.grade(Q["Sum of digits"], code)["verdict"] == "wrong_answer"

def test_recursion_is_required_when_asked():
    r = judge.grade(Q["Power"], "int power(int b, int e) { int r = 1; for (int i = 0; i < e; i++) r *= b; return r; }")
    assert r["verdict"] == "needs_recursion"

def test_empty_and_huge_submissions_are_rejected():
    assert judge.grade(Q["Power"], "   ")["verdict"] == "rejected"
    assert judge.grade(Q["Power"], "x" * 30000)["verdict"] == "rejected"

def test_harness_runs_all_tests_in_one_program():
    src, offset = judge.build_source("struct A{};", "int f() { return 1; }", [("", "f()", "1"), ("int z = 2;", "f() + z", "3")], "N0NCE")
    assert src.count("int main()") == 1 and "@@N0NCE@@0@@" in src and "@@N0NCE@@1@@" in src
    assert src.splitlines()[offset] == "int f() { return 1; }"

# ------------------------------------------------------------------ API with the real compiler
@needs_gpp
def test_submitting_code_updates_mastery_once_and_unlocks_the_solution(local):
    with TestClient(app) as c:
        uid = make_user(c, "Coder", topics=["loops"])
        cq = c.get(f"/code/next?user_id={uid}&concept_id=loops").json()["code_question"]
        assert cq["title"] == "Sum of digits" and len(cq["examples"]) == 2 and "solution" not in cq
        # three honest failures unlock the solution; before that it stays locked
        assert c.post("/code/solution", json={"user_id": uid, "code_question_id": cq["id"]}).status_code == 403
        for _ in range(3):
            r = c.post("/code/submit", json={"user_id": uid, "code_question_id": cq["id"], "code": "int sumDigits(int n) { return 0; }"}).json()
            assert r["verdict"] == "wrong_answer" and not r["solved"]
        assert r["can_show_solution"]
        assert "sumDigits" in c.post("/code/solution", json={"user_id": uid, "code_question_id": cq["id"]}).json()["solution"]
        # now solve it
        good = c.post("/code/submit", json={"user_id": uid, "code_question_id": cq["id"], "code": cq["starter"].replace("return 0;", "int s = 0; while (n > 0) { s += n % 10; n /= 10; } return s;")}).json()
        assert good["verdict"] == "accepted" and good["solved"] and good["mastery"]["score"] > 0.5
        again = c.post("/code/submit", json={"user_id": uid, "code_question_id": cq["id"], "code": cq["starter"].replace("return 0;", "int s = 0; while (n > 0) { s += n % 10; n /= 10; } return s;")}).json()
        assert again["verdict"] == "accepted" and again["mastery"] is None      # counts once
        nxt = c.get(f"/code/next?user_id={uid}&concept_id=loops").json()["code_question"]
        assert nxt["title"] == "Count divisors"                                   # solved ones are not served again

@needs_gpp
def test_code_shows_up_in_practice_at_the_hardest_level_and_can_be_skipped(local):
    with TestClient(app) as c:
        uid = make_user(c, "P", topics=["arrays"])
        q = c.get(f"/diagnostic?user_id={uid}").json()[0]
        from tests.test_practice import _answer
        _answer(c, uid, q["id"], True)                       # score 0.65 -> hardest level
        r = c.get(f"/practice/next?user_id={uid}").json()
        assert r["kind"] == "code" and r["code_question"]["title"] == "Largest element"
        skipped = c.get(f"/practice/next?user_id={uid}&skip={r['code_question']['id']}").json()
        assert skipped["kind"] == "code" and skipped["code_question"]["title"] == "Second largest"
        both = c.get(f"/practice/next?user_id={uid}&skip={r['code_question']['id']},{skipped['code_question']['id']}").json()
        assert both["kind"] == "mcq"

def test_no_code_questions_when_the_runner_is_off():
    with TestClient(app) as c:
        uid = make_user(c, "Q", topics=["arrays"])
        from tests.test_practice import _answer
        _answer(c, uid, c.get(f"/diagnostic?user_id={uid}").json()[0]["id"], True)
        assert c.get(f"/practice/next?user_id={uid}").json()["kind"] == "mcq"
        assert c.get("/code/status").json() == {"enabled": False, "provider": None}
        assert c.get(f"/code/next?user_id={uid}&concept_id=arrays").json() == {"enabled": False, "code_question": None}
        assert c.post("/code/submit", json={"user_id": uid, "code_question_id": 1, "code": "x"}).status_code == 503

def test_runs_are_rate_limited(monkeypatch):
    monkeypatch.setenv("RUNNER", "local")
    monkeypatch.setenv("CODE_MIN_GAP", "60")
    monkeypatch.setattr(judge.runner, "run_cpp", lambda src: runner.RunResult("unavailable", message="x"))
    with TestClient(app) as c:
        uid = make_user(c, "R")
        body = {"user_id": uid, "code_question_id": 1, "code": "int sumDigits(int n) { return 0; }"}
        assert c.post("/code/submit", json=body).status_code == 200
        assert c.post("/code/submit", json=body).status_code == 429

def test_runner_unavailable_is_not_held_against_the_learner(monkeypatch):
    monkeypatch.setenv("RUNNER", "local")
    monkeypatch.setattr(judge.runner, "run_cpp", lambda src: runner.RunResult("unavailable", message="busy"))
    with TestClient(app) as c:
        uid = make_user(c, "U", topics=["loops"])
        r = c.post("/code/submit", json={"user_id": uid, "code_question_id": 1, "code": "int sumDigits(int n) { return 0; }"}).json()
        assert r["verdict"] == "unavailable" and not r["solved"]
        assert c.get(f"/history/{uid}").json()["summary"]["code_runs"] == 0      # nothing was recorded

def test_history_remembers_both_kinds_of_work(monkeypatch):
    monkeypatch.setenv("RUNNER", "local")
    with TestClient(app) as c:
        uid = make_user(c, "H", topics=["loops"])
        q = next(x for x in c.get(f"/diagnostic?user_id={uid}").json() if x["difficulty"] == 2)
        from tests.test_practice import _answer
        _answer(c, uid, q["id"], False)
        monkeypatch.setattr(judge.runner, "run_cpp", lambda src: runner.RunResult("compile_error", message="prog.cpp:20:5: error: oops"))
        cq = c.get(f"/code/next?user_id={uid}&concept_id=loops").json()["code_question"]
        c.post("/code/submit", json={"user_id": uid, "code_question_id": cq["id"], "code": "int sumDigits(int n) { return 0; }"})
        h = c.get(f"/history/{uid}").json()
        assert h["summary"]["attempts"] == 1 and h["summary"]["correct"] == 0 and h["summary"]["accuracy"] == 0
        assert h["summary"]["code_runs"] == 1 and h["summary"]["code_solved"] == 0 and h["summary"]["active_days"] == 1
        assert {i["kind"] for i in h["recent"]} == {"mcq", "code"} and all(not i["correct"] for i in h["recent"])
        assert h["by_topic"][0]["concept_id"] == "loops"
        assert next(i for i in h["recent"] if i["kind"] == "mcq")["misconception"]

# ------------------------------------------------------------------ Judge0 adapter (no network: responses are faked)
def _resp(status, payload, url="https://j0.test/x"):
    return httpx.Response(status, json=payload, request=httpx.Request("POST", url))

@pytest.fixture
def j0(monkeypatch):
    monkeypatch.setenv("RUNNER", "judge0")
    monkeypatch.setenv("JUDGE0_URL", "https://j0.test")
    monkeypatch.setattr(runner, "_language_id", None)
    calls = {"post": [], "get": []}
    monkeypatch.setattr(runner.time, "sleep", lambda s: None)
    return calls

def test_judge0_picks_newest_gcc_and_maps_success(monkeypatch, j0):
    def get(url, headers=None, timeout=None):
        j0["get"].append(url)
        return _resp(200, [{"id": 54, "name": "C++ (GCC 9.2.0)"}, {"id": 105, "name": "C++ (GCC 14.1.0)"}, {"id": 76, "name": "C++ (Clang 7.0.1)"}])
    def post(url, json=None, headers=None, timeout=None):
        j0["post"].append((url, json))
        return _resp(200, {"status": {"id": 3, "description": "Accepted"}, "stdout": "42", "stderr": None})
    monkeypatch.setattr(httpx, "get", get); monkeypatch.setattr(httpx, "post", post)
    res = runner.run_cpp("int main(){}")
    assert res.status == "ok" and res.stdout == "42"
    url, body = j0["post"][0]
    assert url == "https://j0.test/submissions?base64_encoded=false&wait=true" and body["language_id"] == 105 and body["cpu_time_limit"] == 2

def test_judge0_status_codes_are_translated(monkeypatch, j0):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _resp(200, [{"id": 54, "name": "C++ (GCC 9.2.0)"}]))
    cases = {6: ("compile_error", {"compile_output": "bad"}), 5: ("time_limit", {"stdout": "partial"}),
             11: ("runtime_error", {"stderr": "boom"}), 13: ("unavailable", {})}
    for sid, (expected, extra) in cases.items():
        monkeypatch.setattr(httpx, "post", lambda url, json=None, headers=None, timeout=None, sid=sid, extra=extra: _resp(200, {"status": {"id": sid, "description": "x"}, **extra}))
        assert runner.run_cpp("x").status == expected, sid

def test_judge0_polls_when_the_answer_is_not_ready(monkeypatch, j0):
    monkeypatch.setattr(httpx, "get", lambda url, headers=None, timeout=None: _resp(200, {"status": {"id": 3}, "stdout": "ok"}) if "/submissions/" in url else _resp(200, []))
    monkeypatch.setattr(httpx, "post", lambda url, json=None, headers=None, timeout=None: _resp(201, {"token": "abc", "status": {"id": 1}}))
    res = runner.run_cpp("x")
    assert res.status == "ok" and res.stdout == "ok"

def test_judge0_busy_or_down_is_reported_as_unavailable(monkeypatch, j0):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _resp(200, []))
    for code in (429, 502):
        monkeypatch.setattr(httpx, "post", lambda url, json=None, headers=None, timeout=None, code=code: _resp(code, {"error": "x"}))
        assert runner.run_cpp("x").status == "unavailable"
    def boom(*a, **k): raise httpx.ConnectError("no network")
    monkeypatch.setattr(httpx, "post", boom)
    assert runner.run_cpp("x").status == "unavailable"

def test_judge0_retries_without_custom_limits_if_the_server_rejects_them(monkeypatch, j0):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _resp(200, []))
    bodies = []
    def post(url, json=None, headers=None, timeout=None):
        bodies.append(json)
        return _resp(422, {"error": "limit too high"}) if "cpu_time_limit" in json else _resp(200, {"status": {"id": 3}, "stdout": "1"})
    monkeypatch.setattr(httpx, "post", post)
    assert runner.run_cpp("x").status == "ok" and len(bodies) == 2 and "cpu_time_limit" not in bodies[1]

def test_judge0_token_header_is_sent_only_when_configured(monkeypatch, j0):
    seen = []
    monkeypatch.setattr(httpx, "get", lambda url, headers=None, timeout=None: seen.append(headers) or _resp(200, []))
    monkeypatch.setattr(httpx, "post", lambda url, json=None, headers=None, timeout=None: seen.append(headers) or _resp(200, {"status": {"id": 3}, "stdout": ""}))
    runner.run_cpp("x")
    assert all("X-Auth-Token" not in h for h in seen)
    monkeypatch.setenv("JUDGE0_KEY", "secret-token")
    seen.clear(); monkeypatch.setattr(runner, "_language_id", None)
    runner.run_cpp("x")
    assert all(h["X-Auth-Token"] == "secret-token" for h in seen)

def test_selftest_endpoint(monkeypatch):
    monkeypatch.setenv("RUNNER", "judge0")
    monkeypatch.setattr(runner, "run_cpp", lambda src: runner.RunResult("ok", stdout="42"))
    with TestClient(app) as c:
        make_user(c, "S")
        assert c.get("/code/selftest").json() == {"ok": True, "provider": "judge0", "status": "ok", "message": ""}
