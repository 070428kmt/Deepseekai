from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.auth import check_rate_limit, decode_token


async def test_login_wrong_password(client):
    r = await client.post("/api/auth/login", json={"username": "admin", "password": "no"})
    assert r.status_code == 401
    assert r.json()["detail"] == "用户名或密码错误"


async def test_login_ok_returns_valid_token(client, settings):
    r = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "pw123"}
    )
    assert r.status_code == 200
    body = r.json()
    assert decode_token(body["token"], settings) == "admin"
    assert "expires_at" in body


def test_expired_token_rejected(settings):
    payload = {
        "sub": "admin",
        "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_token(token, settings)


def test_forged_token_rejected(settings):
    payload = {
        "sub": "admin",
        "exp": datetime.now(timezone.utc) + timedelta(days=1),
    }
    token = jwt.encode(payload, "wrong-secret", algorithm="HS256")
    with pytest.raises(jwt.PyJWTError):
        decode_token(token, settings)


def test_rate_limit_11th_call_blocked():
    assert all(check_rate_limit("1.2.3.4") for _ in range(10))
    assert check_rate_limit("1.2.3.4") is False


async def test_login_non_ascii_password(client, settings):
    settings.auth_password = "中文密码123"
    r = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "中文密码123"}
    )
    assert r.status_code == 200


async def test_login_wrong_non_ascii_password_401(client, settings):
    settings.auth_password = "中文密码123"
    r = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "错误密码"}
    )
    assert r.status_code == 401