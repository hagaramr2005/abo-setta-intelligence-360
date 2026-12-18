"""Opt-in, same-origin application accounts for controlled local deployments."""

import hashlib
import hmac
import os
from collections import defaultdict, deque
from secrets import token_hex, token_urlsafe
from threading import Lock
from time import monotonic

from pydantic import BaseModel, Field


ROLES = {"owner", "manager", "analyst", "technical"}
COOKIE = "abo_session"
MAX_AGE = 8 * 60 * 60
WORK_FACTOR = 600_000
DUMMY_HASH = ""
lock = Lock()
sessions = {}
attempts = defaultdict(deque)


class SignIn(BaseModel):
    model_config = {"extra": "forbid"}
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


def hash_password(password):
    salt = token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), WORK_FACTOR)
    return f"{salt}:{digest.hex()}"


def valid_password(password, value):
    try:
        salt, digest = value.split(":")
        salt, digest = bytes.fromhex(salt), bytes.fromhex(digest)
        if len(salt) != 16 or len(digest) != 32:
            raise ValueError
    except ValueError:
        salt, digest = bytes(16), bytes(32)
    expected = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, WORK_FACTOR)
    return hmac.compare_digest(expected, digest)


def accounts_path():
    return os.environ.get("ABO_ACCOUNTS_FILE")


def login(username, password, client):
    import json
    from pathlib import Path

    now = monotonic()
    with lock:
        window = attempts[client]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= 8:
            return "rate_limited", None
        window.append(now)
    accounts = json.loads(Path(accounts_path()).read_text(encoding="utf-8"))
    account = accounts.get(username) or {}
    if not valid_password(password, account.get("password_hash", DUMMY_HASH)) or account.get("role") not in ROLES:
        return "denied", None
    token = token_urlsafe(32)
    with lock:
        expired = [key for key, value in sessions.items() if value[2] <= now]
        for key in expired:
            sessions.pop(key)
        if len(sessions) >= 256:
            sessions.pop(min(sessions, key=lambda key: sessions[key][2]))
        sessions[token] = (username, account["role"], now + MAX_AGE)
    return "ok", token


def identity(request):
    if not accounts_path():
        return "local", "owner"
    token = request.cookies.get(COOKIE, "")
    with lock:
        session = sessions.get(token)
        if session and session[2] > monotonic():
            return session[:2]
        sessions.pop(token, None)
    return None


def logout(request):
    with lock:
        sessions.pop(request.cookies.get(COOKIE, ""), None)


TECHNICAL = {"quality", "etl", "warehouse", "engineering", "profiling"}
MANAGER = {"store", "catalog", "decisions", "inventory", "actions", "taxonomy"}


def allowed(path, method, role):
    if role == "owner":
        return True
    parts = path.strip("/").split("/")
    if len(parts) < 2:
        return False
    endpoint = parts[1]
    page = parts[2] if len(parts) > 2 else ""
    if endpoint in {"meta", "freshness"}:
        return method == "GET"
    if role == "technical":
        return ((endpoint in {"view", "export", "reports"} and page in TECHNICAL and method == "GET")
                or endpoint in {"lineage", "warehouse", "etl", "quality", "openapi.json", "docs"}
                or endpoint == "detail" and page == "issues")
    if role == "analyst":
        if page in {"memory", "experiments"}:
            return False
        return method == "GET" and (endpoint in {"metrics", "copilot", "workspace", "reports"}
                                     and page not in TECHNICAL | {"decisions"}
                                     or endpoint in {"view", "export"} and page not in TECHNICAL | {"decisions", "invoice_review"}
                                     or endpoint == "detail" and page not in {"issues", "alerts"})
    return (endpoint in {"view", "reports", "workspace", "export"} and page in MANAGER and method == "GET"
            or endpoint == "decisions"
            or endpoint == "detail" and page in {"stock", "inventory"}
            or endpoint == "alerts" and method == "POST")
