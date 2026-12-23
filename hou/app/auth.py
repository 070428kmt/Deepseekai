import time
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings

_RATE_BUCKET: dict[str, list[float]] = {}
_RATE_WINDOW = 60.0
_RATE_MAX = 10

_bearer = HTTPBearer(auto_error=False)


def create_token(username: str, settings: Settings) -> tuple[str, datetime]:
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.jwt_expire_days)
    token = jwt.encode(
        {"sub": username, "exp": expires_at}, settings.jwt_secret, algorithm="HS256"
    )
    return token, expires_at


def decode_token(token: str, settings: Settings) -> str:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    sub = payload.get("sub")
    if not sub:
        raise jwt.InvalidTokenError("missing sub")
    return sub


def check_rate_limit(client_ip: str) -> bool:
    now = time.monotonic()
    hits = [t for t in _RATE_BUCKET.get(client_ip, []) if now - t < _RATE_WINDOW]
    if len(hits) >= _RATE_MAX:
        _RATE_BUCKET[client_ip] = hits
        return False
    hits.append(now)
    _RATE_BUCKET[client_ip] = hits
    return True


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    try:
        return decode_token(credentials.credentials, settings)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")