"""Sign-in: Google ID tokens are verified here, then MindMate issues its own signed session token."""
import logging
import os
import secrets
import time

import jwt
from fastapi import HTTPException, Request

log = logging.getLogger("mindmate.auth")

SESSION_DAYS = 30
GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")

_secret = os.getenv("SESSION_SECRET")
if not _secret:
    log.warning("SESSION_SECRET is not set: sign-ins will stop working every time the server restarts. Set it in production.")
SESSION_SECRET = _secret or secrets.token_hex(32)
_jwks = None

def google_client_id():
    return os.getenv("GOOGLE_CLIENT_ID") or None

def make_token(user_id: int, kind: str) -> str:
    now = int(time.time())
    return jwt.encode({"uid": user_id, "kind": kind, "iat": now, "exp": now + SESSION_DAYS * 86400}, SESSION_SECRET, algorithm="HS256")

def read_token(request: Request):
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    try:
        return jwt.decode(header[7:].strip(), SESSION_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None

def current(request: Request) -> dict:
    claims = read_token(request)
    if not claims:
        raise HTTPException(401, "Please sign in again")
    return claims

def require(request: Request, user_id: int) -> dict:
    """The caller must be signed in as exactly this learner."""
    claims = current(request)
    if claims.get("uid") != user_id:
        raise HTTPException(403, "This is not your account")
    return claims

def verify_google(credential: str) -> dict:
    cid = google_client_id()
    if not cid:
        raise HTTPException(503, "Google sign-in is not set up on this server")
    global _jwks
    try:
        _jwks = _jwks or jwt.PyJWKClient(GOOGLE_CERTS_URL)
        key = _jwks.get_signing_key_from_jwt(credential).key
        claims = jwt.decode(credential, key, algorithms=["RS256"], audience=cid, leeway=10,
                            options={"require": ["exp", "iat", "sub", "aud"]})
    except jwt.PyJWTError as e:
        log.warning("Google token rejected: %s", type(e).__name__)
        raise HTTPException(401, "Google sign-in failed. Please try again.")
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise HTTPException(401, "Google sign-in failed. Please try again.")
    return claims
