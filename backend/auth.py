"""Local JWT sessions. Resolve active users and project roles from SQL on each request."""

import os
import secrets
import time

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db, get_session_local
from .locks import project_lock
from .models import LoginGuard, Project, ProjectMember, User
from .schemas import LoginRequest, TokenResponse, UserCreate, UserOut

router = APIRouter(prefix="/api/auth")
bearer = HTTPBearer(auto_error=False)
ISSUER = "reviewpulse"
AUDIENCE = "reviewpulse-api"
TTL = 24 * 60 * 60
_KEY = os.getenv("REVIEWPULSE_JWT_SECRET") or secrets.token_urlsafe(48)
if len(_KEY.encode()) < 32:
    raise RuntimeError("Configure at least 32 random bytes for REVIEWPULSE_JWT_SECRET")
_DUMMY = bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())


def hash_password(password: str) -> str:
    raw = password.encode()
    if len(raw) > 72:
        raise ValueError("Password exceeds bcrypt input limit")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode()


def issue_token(user_id: int) -> str:
    now = int(time.time())
    return jwt.encode(
        dict(
            sub=str(user_id),
            iss=ISSUER,
            aud=AUDIENCE,
            iat=now,
            exp=now + TTL,
            jti=secrets.token_hex(16),
        ),
        _KEY,
        algorithm="HS256",
    )


def unauthorized():
    return HTTPException(
        401, "Valid sign-in required", headers={"WWW-Authenticate": "Bearer"}
    )


def token_subject(token: str) -> int:
    try:
        claims = jwt.decode(
            token,
            _KEY,
            algorithms=["HS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["sub", "iat", "exp", "jti"]},
        )
        uid = int(claims["sub"])
        if not (0 < uid < 2**63 and 0 < claims["exp"] - claims["iat"] <= TTL):
            raise ValueError
        return uid
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError):
        raise unauthorized() from None


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
):
    if not credentials:
        raise unauthorized()
    user = db.get(User, token_subject(credentials.credentials))
    if not user or not user.active:
        raise unauthorized()
    return user


def membership(
    project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    member = db.get(ProjectMember, (user.id, project_id))
    if member:
        return member
    if db.get(Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    raise HTTPException(403, "Project membership required")


def owner(member: ProjectMember = Depends(membership)):
    if member.role != "Owner":
        raise HTTPException(403, "Project owner required")
    return member


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: UserCreate, response: Response, db: Session = Depends(get_db)):
    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This email is already registered") from None
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=issue_token(user.id))


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=body.email.strip().lower()).first()
    if user is None:
        bcrypt.checkpw(body.password.encode(), _DUMMY)
        raise unauthorized()
    user_id = user.id
    db.close()  # Release the read connection before waiting on a busy login guard.
    with (
        project_lock(user_id, wait=True, namespace=1358047),
        get_session_local().begin() as login_db,
    ):
        user = login_db.get(User, user_id)
        now = int(time.time())
        guard = login_db.get(LoginGuard, user_id)
        if guard and guard.blocked_until > now:
            raise HTTPException(429, "Sign-in blocked. Try again in 15 minutes")
        enabled = user and user.active and user.password_hash.startswith("$2")
        valid = bcrypt.checkpw(
            body.password.encode(), user.password_hash.encode() if enabled else _DUMMY
        )
        if enabled and valid:
            if guard:
                login_db.delete(guard)
        elif enabled:
            if not guard:
                guard = LoginGuard(user_id=user_id, failures=0)
                login_db.add(guard)
            guard.failures += 1
            if guard.failures >= 5:
                guard.failures = 0
                guard.blocked_until = now + 900
    if not (enabled and valid):
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=issue_token(user_id))


@router.get("/me", response_model=UserOut)
def read_account(user: User = Depends(current_user)):
    return user
