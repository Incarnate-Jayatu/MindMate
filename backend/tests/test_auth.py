import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app import auth
from app.main import app
from tests.helpers import make_user

def _claims(sub="g-1", name="Asha Rao", email="asha@example.com", **extra):
    return {"sub": sub, "name": name, "email": email, "picture": "https://example.com/a.png", **extra}

def _fresh():
    return TestClient(app)

def test_every_learner_route_needs_sign_in():
    with _fresh() as c:
        uid = make_user(c, "A")
        c.headers.pop("Authorization")
        for method, url in [("get", f"/map/{uid}"), ("get", f"/insights/{uid}"), ("get", f"/history/{uid}"),
                            ("get", f"/practice/next?user_id={uid}"), ("get", f"/users/{uid}/topics"), ("get", "/auth/me")]:
            assert getattr(c, method)(url).status_code == 401, url
        assert c.post("/attempts", json={"user_id": uid, "question_id": 1, "choice": "A"}).status_code == 401
        c.headers["Authorization"] = "Bearer not-a-real-token"
        assert c.get(f"/map/{uid}").status_code == 401

def test_learners_cannot_see_each_other():
    with _fresh() as c:
        a = make_user(c, "A")
        token_a = c.headers["Authorization"]
        b = make_user(c, "B")
        assert c.get(f"/map/{b}").status_code == 200
        assert c.get(f"/map/{a}").status_code == 403
        assert c.put(f"/users/{a}/topics", json={"topics": ["bits"]}).status_code == 403
        assert c.post("/attempts", json={"user_id": a, "question_id": 1, "choice": "A"}).status_code == 403
        c.headers["Authorization"] = token_a
        assert c.get(f"/map/{a}").status_code == 200

def test_expired_and_tampered_tokens_are_rejected():
    with _fresh() as c:
        uid = make_user(c, "A")
        old = jwt.encode({"uid": uid, "kind": "guest", "exp": int(time.time()) - 10}, auth.SESSION_SECRET, algorithm="HS256")
        c.headers["Authorization"] = f"Bearer {old}"
        assert c.get("/auth/me").status_code == 401
        forged = jwt.encode({"uid": uid, "kind": "guest", "exp": int(time.time()) + 999}, "some-other-secret-some-other-secret", algorithm="HS256")
        c.headers["Authorization"] = f"Bearer {forged}"
        assert c.get("/auth/me").status_code == 401

def test_google_sign_in_creates_one_account_and_remembers_it(monkeypatch):
    monkeypatch.setattr(auth, "verify_google", lambda credential: _claims())
    with _fresh() as c:
        first = c.post("/auth/google", json={"credential": "x"}).json()
        assert first["user"]["kind"] == "google" and first["user"]["name"] == "Asha Rao" and first["user"]["email"] == "asha@example.com"
        c.headers["Authorization"] = f"Bearer {first['token']}"
        me = c.get("/auth/me").json()
        assert me["id"] == first["user"]["id"] and me["picture"] == "https://example.com/a.png"
        # signing in again (another browser, later) gives the same learner
        c2 = _fresh()
        again = c2.post("/auth/google", json={"credential": "y"}).json()
        assert again["user"]["id"] == first["user"]["id"]

def test_guest_progress_moves_into_the_google_account(monkeypatch):
    monkeypatch.setattr(auth, "verify_google", lambda credential: _claims(sub="g-guest-link"))
    with _fresh() as c:
        guest = make_user(c, "Temp")
        q = c.get("/diagnostic").json()[0]
        c.post("/attempts", json={"user_id": guest, "question_id": q["id"], "choice": "A"})
        signed = c.post("/auth/google", json={"credential": "x"}).json()   # still sends the guest token
        assert signed["user"]["id"] == guest and signed["user"]["attempts"] == 1 and signed["user"]["kind"] == "google"

def test_existing_google_account_wins_over_a_new_guest(monkeypatch):
    monkeypatch.setattr(auth, "verify_google", lambda credential: _claims(sub="g-existing"))
    with _fresh() as c:
        owner = c.post("/auth/google", json={"credential": "x"}).json()["user"]["id"]
        guest = make_user(c, "Temp")
        assert guest != owner
        assert c.post("/auth/google", json={"credential": "x"}).json()["user"]["id"] == owner

def test_google_not_configured(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID")
    with _fresh() as c:
        assert c.get("/auth/config").json() == {"google_client_id": None}
        assert c.post("/auth/google", json={"credential": "x"}).status_code == 503

# ---- the real verification code, with a locally generated Google-style key ----
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)

class _FakeJwks:
    def get_signing_key_from_jwt(self, token):
        class K: key = KEY.public_key()
        return K()

def _google_token(**over):
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": "test-client-id", "sub": "123", "iat": now, "exp": now + 600, **over}
    return jwt.encode(claims, KEY, algorithm="RS256")

@pytest.fixture
def fake_google(monkeypatch):
    monkeypatch.setattr(auth, "_jwks", _FakeJwks())

def test_valid_google_token_is_accepted(fake_google):
    assert auth.verify_google(_google_token(name="Asha"))["name"] == "Asha"
    assert auth.verify_google(_google_token(iss="accounts.google.com"))["sub"] == "123"

@pytest.mark.parametrize("bad", [dict(aud="someone-elses-app"), dict(iss="https://evil.example.com"), dict(exp=int(time.time()) - 600)])
def test_bad_google_tokens_are_rejected(fake_google, bad):
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as e:
        auth.verify_google(_google_token(**bad))
    assert e.value.status_code == 401

def test_token_signed_with_a_different_key_is_rejected(fake_google):
    from fastapi import HTTPException
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    forged = jwt.encode({"iss": "accounts.google.com", "aud": "test-client-id", "sub": "1", "iat": now, "exp": now + 60}, other, algorithm="RS256")
    with pytest.raises(HTTPException):
        auth.verify_google(forged)
