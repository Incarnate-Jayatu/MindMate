import os
import tempfile

# Set before the app is imported anywhere. Real keys on the developer's machine must never leak into tests.
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["RUNNER"] = "off"
os.environ["SESSION_SECRET"] = "test-secret-test-secret-test-secret-123"
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id"
os.environ["CODE_MIN_GAP"] = "0"
for name in ("GROQ_API_KEY", "ANTHROPIC_API_KEY", "GROQ_MODEL", "JUDGE0_URL", "JUDGE0_KEY"):
    os.environ.pop(name, None)
