import secrets

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import check_rate_limit, create_token
from app.config import Settings, get_settings
from app.schemas import LoginRequest, LoginResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
):
    client_ip = request.client.host if request.client else "unknown"
    if not check_rate_limit(client_ip):
        raise HTTPException(status_code=429, detail="尝试过于频繁，请稍后再试")
    ok_user = secrets.compare_digest(
        body.username.encode("utf-8"), settings.auth_username.encode("utf-8")
    )
    ok_pass = secrets.compare_digest(
        body.password.encode("utf-8"), settings.auth_password.encode("utf-8")
    )
    if not (ok_user and ok_pass):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token, expires_at = create_token(body.username, settings)
    return LoginResponse(token=token, expires_at=expires_at)