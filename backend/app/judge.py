"""Grades a learner's function: wraps it in a test harness, runs it once, compares every printed result."""
import re
import secrets

from . import runner

INCLUDES = ("#include <iostream>\n#include <string>\n#include <vector>\n#include <stack>\n#include <queue>\n"
            "#include <algorithm>\n#include <sstream>\n#include <cmath>\n#include <climits>\nusing namespace std;\n")
MAX_CODE = 20_000

def build_source(prelude: str, code: str, tests, nonce: str):
    """Returns (full program, number of lines that come before the learner's code)."""
    prefix = INCLUDES + (prelude + "\n" if prelude else "")
    body = ["\nint main() {\n  cout << boolalpha;\n"]
    for i, (setup, expr, _expected) in enumerate(tests):
        body.append(f'  {{ {setup}\n    cout << "@@{nonce}@@{i}@@" << ({expr}) << endl; }}\n')
    body.append("  return 0;\n}\n")
    return prefix + code + "\n" + "".join(body), prefix.count("\n")

def _readable_errors(message: str, offset: int, code_lines: int) -> str:
    """Show compiler messages with the learner's own line numbers, without paths, warnings or test-harness noise."""
    def own(n: int):
        line = n - offset
        return line if 1 <= line <= code_lines + 1 else None

    out, skip = [], False
    for raw in message.splitlines():
        m = re.match(r"^[\w./\\-]+\.(?:cpp|cc|cxx):(\d+):(?:\d+:)?\s*(\w+):\s*(.*)$", raw)
        if m:
            line = own(int(m.group(1)))
            skip = line is None or m.group(2) != "error"       # keep errors in the learner's code only
            if not skip:
                out.append(f"line {line}: {m.group(2)}: {m.group(3)}")
            continue
        if re.match(r"^[\w./\\-]+\.(?:cpp|cc|cxx): In ", raw):
            skip = False
            out.append(re.sub(r"^[\w./\\-]+\.(?:cpp|cc|cxx): ", "", raw))
            continue
        g = re.match(r"^(\s*)(\d+) \|(.*)$", raw)               # the quoted source line: fix its number too
        if g and not skip:
            line = own(int(g.group(2)))
            if line is not None:
                out.append(f"{g.group(1)}{line} |{g.group(3)}")
            continue
        if not skip and raw.strip():
            out.append(raw)
    text = "\n".join(out).strip()
    return (text or "Your code did not compile.")[:1500]

def _parse(stdout: str, nonce: str) -> dict:
    prefix, found = f"@@{nonce}@@", {}
    for line in stdout.splitlines():
        if line.startswith(prefix):
            idx, _, value = line[len(prefix):].partition("@@")
            if idx.isdigit():
                found[int(idx)] = value
    return found

def grade(q, code: str) -> dict:
    total = len(q.tests)
    base = {"passed": 0, "total": total}
    if not code.strip():
        return {**base, "verdict": "rejected", "message": "Write your function first."}
    if len(code) > MAX_CODE:
        return {**base, "verdict": "rejected", "message": "Your code is too long."}
    if q.must_recurse and len(re.findall(rf"\b{re.escape(q.must_recurse)}\s*\(", code)) < 2:
        return {**base, "verdict": "needs_recursion", "message": f"Solve this with recursion: {q.must_recurse} should call itself."}
    nonce = secrets.token_hex(6)
    source, offset = build_source(q.prelude, code, q.tests, nonce)
    res = runner.run_cpp(source)
    if res.status == "unavailable":
        return {**base, "verdict": "unavailable", "message": res.message}
    if res.status == "compile_error":
        return {**base, "verdict": "compile_error", "message": _readable_errors(res.message, offset, code.count("\n") + 1)}
    got = _parse(res.stdout, nonce)
    passed, first_fail = 0, None
    for i, (setup, expr, expected) in enumerate(q.tests):
        actual = got.get(i)
        if actual is not None and actual.strip() == expected.strip():
            passed += 1
        elif first_fail is None:
            first_fail = {"test": i + 1, "setup": setup, "expr": expr, "expected": expected,
                          "got": None if actual is None else actual[:200]}
    result = {"passed": passed, "total": total, "fail": first_fail}
    if res.status == "time_limit":
        return {**result, "verdict": "time_limit", "message": "Your code took too long. Look for an infinite loop."}
    if res.status == "runtime_error":
        return {**result, "verdict": "runtime_error", "message": res.message or "Your program crashed."}
    if first_fail is None:
        return {**result, "verdict": "accepted", "message": "All tests passed."}
    return {**result, "verdict": "wrong_answer", "message": f"Test {first_fail['test']} gave a different answer."}
