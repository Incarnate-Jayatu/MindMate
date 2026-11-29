"""Runs a C++ program somewhere safe and reports what happened.

RUNNER=judge0 (default)  public Judge0 CE service, or your own via JUDGE0_URL (and JUDGE0_KEY if it needs a token)
RUNNER=local             g++ on this machine. For development only: it is NOT a secure sandbox.
RUNNER=off               code questions are switched off
"""
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass

import httpx

log = logging.getLogger("mindmate.runner")
MAX_OUTPUT = 200_000

@dataclass
class RunResult:
    status: str  # ok | compile_error | runtime_error | time_limit | unavailable
    stdout: str = ""
    message: str = ""

def provider():
    p = (os.getenv("RUNNER") or "judge0").strip().lower()
    return None if p in ("off", "none", "") else p

def enabled() -> bool:
    return provider() is not None

def run_cpp(source: str) -> RunResult:
    p = provider()
    try:
        if p == "local":
            return _run_local(source)
        if p == "judge0":
            return _run_judge0(source)
    except Exception as e:  # network trouble, bad response, ...
        log.warning("code runner failed: %s", type(e).__name__)
        return RunResult("unavailable", message=f"The code runner did not answer ({type(e).__name__}).")
    return RunResult("unavailable", message="Code questions are switched off.")

# ---------------- local (development only) ----------------
def _run_local(source: str) -> RunResult:
    if not shutil.which("g++"):
        return RunResult("unavailable", message="g++ is not installed on this machine.")
    import resource
    with tempfile.TemporaryDirectory() as d:
        src, exe = os.path.join(d, "prog.cpp"), os.path.join(d, "prog")
        with open(src, "w") as f:
            f.write(source)
        try:
            b = subprocess.run(["g++", "-std=c++17", "-O1", "-o", exe, src], capture_output=True, text=True, timeout=40, cwd=d)
        except subprocess.TimeoutExpired:
            return RunResult("compile_error", message="Compiling took too long.")
        if b.returncode != 0:
            return RunResult("compile_error", message=b.stderr)

        def limits():
            resource.setrlimit(resource.RLIMIT_CPU, (2, 4))
            resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))

        try:
            r = subprocess.run([exe], capture_output=True, text=True, timeout=5, cwd=d, env={}, preexec_fn=limits)
        except subprocess.TimeoutExpired as e:
            out = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return RunResult("time_limit", stdout=out[:MAX_OUTPUT])
        out = r.stdout[:MAX_OUTPUT]
        if r.returncode in (-24, -9):  # SIGXCPU / SIGKILL: used up its CPU time
            return RunResult("time_limit", stdout=out)
        if r.returncode != 0:
            return RunResult("runtime_error", stdout=out, message=(r.stderr or f"The program stopped with code {r.returncode}.")[:1500])
        return RunResult("ok", stdout=out)

# ---------------- Judge0 ----------------
_language_id = None

def _headers():
    h = {"Content-Type": "application/json", "User-Agent": "MindMate/1.0"}
    if os.getenv("JUDGE0_KEY"):
        h["X-Auth-Token"] = os.environ["JUDGE0_KEY"]
    return h

def _cpp_language_id(base: str) -> int:
    """Newest 'C++ (GCC x.y.z)' the server offers; falls back to 54 (GCC 9.2.0)."""
    global _language_id
    if _language_id:
        return _language_id
    best, best_id = (0,), 54
    try:
        r = httpx.get(f"{base}/languages", headers=_headers(), timeout=15)
        r.raise_for_status()
        for lang in r.json():
            m = re.match(r"C\+\+ \(GCC (\d+(?:\.\d+)*)\)", lang.get("name", ""))
            if m:
                version = tuple(int(x) for x in m.group(1).split("."))
                if version > best:
                    best, best_id = version, lang["id"]
    except Exception:
        pass
    _language_id = best_id
    return best_id

def _run_judge0(source: str) -> RunResult:
    base = (os.getenv("JUDGE0_URL") or "https://ce.judge0.com").rstrip("/")
    body = {"source_code": source, "language_id": _cpp_language_id(base), "stdin": "",
            "cpu_time_limit": 2, "wall_time_limit": 6, "memory_limit": 256000}
    data = None
    for attempt_body in (body, {k: body[k] for k in ("source_code", "language_id", "stdin")}):
        r = httpx.post(f"{base}/submissions?base64_encoded=false&wait=true", json=attempt_body, headers=_headers(), timeout=40)
        if r.status_code in (200, 201):
            data = r.json()
            break
        if r.status_code == 429:
            return RunResult("unavailable", message="The code runner is busy. Try again in a few seconds.")
        if r.status_code >= 500:
            return RunResult("unavailable", message=f"The code runner had a problem (HTTP {r.status_code}).")
        # 4xx: maybe wait=true or the custom limits are not allowed here; retry without the limits, then poll
    if data is None:
        r = httpx.post(f"{base}/submissions?base64_encoded=false", json={k: body[k] for k in ("source_code", "language_id", "stdin")},
                       headers=_headers(), timeout=30)
        if r.status_code not in (200, 201):
            return RunResult("unavailable", message=f"The code runner refused the request (HTTP {r.status_code}).")
        data = r.json()
    token = data.get("token")
    for _ in range(20):  # poll until the verdict is ready
        if (data.get("status") or {}).get("id", 0) > 2:
            break
        if not token:
            return RunResult("unavailable", message="The code runner gave an unexpected answer.")
        time.sleep(1)
        data = httpx.get(f"{base}/submissions/{token}?base64_encoded=false", headers=_headers(), timeout=20).json()
    else:
        return RunResult("unavailable", message="The code runner took too long to answer.")
    return _from_judge0(data)

def _from_judge0(data: dict) -> RunResult:
    sid = (data.get("status") or {}).get("id", 0)
    out = (data.get("stdout") or "")[:MAX_OUTPUT]
    if sid == 6:
        return RunResult("compile_error", message=data.get("compile_output") or "The code did not compile.")
    if sid == 5:
        return RunResult("time_limit", stdout=out)
    if sid in (3, 4):
        return RunResult("ok", stdout=out)
    if 7 <= sid <= 12:
        return RunResult("runtime_error", stdout=out, message=(data.get("stderr") or (data.get("status") or {}).get("description") or "")[:1500])
    return RunResult("unavailable", message="The code runner could not run this program.")
