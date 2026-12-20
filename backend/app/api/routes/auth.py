import hashlib
import secrets
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession, require_role
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import LoginSession, SecurityEvent, User
from app.schemas.user import Token, UserCreate, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])
Admin = Annotated[User, Depends(require_role("admin"))]
LIFETIME = 7 * 86400
DUMMY = hash_password(secrets.token_hex(16))
COOKIE_PATH = "/api/auth/refresh"


class Recovery(BaseModel):
    email: EmailStr


class Password(BaseModel):
    password: SecretStr


class Replacement(Password):
    current: SecretStr


class Reset(Password):
    code: str = Field(min_length=30, max_length=128)


class Lock(BaseModel):
    locked: bool = Field(strict=True)


def audit(db, action, actor=None, target=None):
    db.add(SecurityEvent(action=action, actor_id=actor, target_id=target))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def locked_row(db, uid):
    user = db.scalar(
        select(User)
        .where(User.id == uid)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not user:
        raise HTTPException(404, "Không tìm thấy tài khoản")
    return user


def revoke(db, user):
    user.auth_version += 1
    user.reset_digest = None
    user.reset_until = 0
    user.recovery_requested = False
    user.failures = user.failed_since = 0
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))


def issue(request, response, user, session):
    raw = secrets.token_urlsafe(32)
    session.digest = digest(raw)
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        "dc_refresh_" + session.id,
        raw,
        path=COOKIE_PATH,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https"
        or request.url.hostname not in ("localhost", "127.0.0.1", "testserver"),
        max_age=max(0, session.expires - int(time.time())),
    )
    return Token(
        session_id=session.id,
        access_token=create_access_token(str(user.id), user.auth_version, session.id),
    )


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserCreate, db: DbSession):
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()
        audit(db, "register", user.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email đã được đăng ký")
    return user


def authenticate(db, user, password):
    now = int(time.time())
    if user and now - user.failed_since < 300 and user.failures >= 5:
        raise HTTPException(
            429, "Thử lại sau ít phút", headers={"Retry-After": str(300 - now + user.failed_since)}
        )
    valid = verify_password(
        password, user.password_hash if user and user.password_hash != "!" else DUMMY
    )
    if not user or not valid or user.locked or user.password_hash == "!":
        if user:
            if now - user.failed_since >= 300:
                user.failed_since, user.failures = now, 0
            user.failures += 1
            audit(db, "login_failed", target=user.id)
            db.commit()
        raise HTTPException(401, "Sai thông tin đăng nhập hoặc tài khoản bị khóa")
    user.failures = user.failed_since = 0


@router.post("/login")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
    request: Request,
    response: Response,
) -> Token:
    user = db.scalar(select(User).where(User.email == form.username.lower()).with_for_update())
    authenticate(db, user, form.password)
    now = int(time.time())
    db.execute(
        delete(LoginSession).where(LoginSession.user_id == user.id, LoginSession.expires <= now)
    )
    session = LoginSession(id=secrets.token_hex(16), user_id=user.id, expires=now + LIFETIME)
    result = issue(request, response, user, session)
    db.add(session)
    audit(db, "login", user.id)
    db.commit()
    return result


@router.post("/refresh")
def refresh(request: Request, response: Response, db: DbSession) -> Token:
    sid = request.headers.get("X-Doc-Session", "")
    raw = request.cookies.get("dc_refresh_" + sid)
    error = HTTPException(401, "Phiên đã hết hạn")
    if not raw or len(sid) != 32:
        raise error
    uid = db.scalar(select(LoginSession.user_id).where(LoginSession.id == sid))
    if not uid:
        raise error
    user = locked_row(db, uid)
    session = db.scalar(select(LoginSession).where(LoginSession.id == sid).with_for_update())
    if (
        not session
        or user.locked
        or session.expires <= int(time.time())
        or not secrets.compare_digest(session.digest, digest(raw))
    ):
        raise error
    result = issue(request, response, user, session)
    db.commit()
    return result


@router.post("/logout", status_code=204)
def logout(user: CurrentUser, db: DbSession, request: Request, response: Response):
    sid = request.state.sid
    if sid:
        db.execute(delete(LoginSession).where(LoginSession.id == sid))
        response.delete_cookie("dc_refresh_" + sid, path=COOKIE_PATH)
    audit(db, "logout", user.id)
    db.commit()


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


def replace_password(db, user, data):
    password = data.password.get_secret_value()
    if len(password) < 8 or len(password.encode()) > 72:
        raise HTTPException(422, "Mật khẩu cần ít nhất 8 ký tự và tối đa 72 byte UTF-8")
    user.password_hash = hash_password(password)
    revoke(db, user)


@router.post("/password", status_code=204)
def password(user: CurrentUser, db: DbSession, data: Replacement):
    user = locked_row(db, user.id)
    try:
        authenticate(db, user, data.current.get_secret_value())
    except HTTPException as exc:
        if exc.status_code == 401:
            raise HTTPException(400, "Mật khẩu hiện tại không đúng")
        raise
    replace_password(db, user, data)
    audit(db, "password_changed", user.id)
    db.commit()


@router.post("/forgot", status_code=202)
def forgot(data: Recovery, db: DbSession):
    user = db.scalar(select(User).where(User.email == data.email.lower()).with_for_update())
    if user and not user.locked and user.password_hash != "!" and not user.recovery_requested:
        user.recovery_requested = True
        audit(db, "recovery_requested", target=user.id)
        db.commit()
    return {
        "message": "Nếu tài khoản hợp lệ, hãy liên hệ quản trị viên để xác minh danh tính và nhận mã."
    }


@router.post("/reset", status_code=204)
def reset(data: Reset, db: DbSession):
    user = db.scalar(select(User).where(User.reset_digest == digest(data.code)).with_for_update())
    if not user or user.locked or user.reset_until <= int(time.time()) or user.password_hash == "!":
        raise HTTPException(400, "Mã không hợp lệ hoặc đã hết hạn")
    replace_password(db, user, data)
    audit(db, "password_reset", target=user.id)
    db.commit()


@router.get("/users")
def users(
    admin: Admin, db: DbSession, offset: int = Query(0, ge=0), q: str = Query("", max_length=255)
):
    rows = db.scalars(
        select(User)
        .where(User.password_hash != "!", User.email.contains(q.lower(), autoescape=True))
        .order_by(User.recovery_requested.desc(), User.id)
        .offset(offset)
        .limit(25)
    )
    return [
        dict(id=u.id, email=u.email, role=u.role, locked=u.locked, pending=u.recovery_requested)
        for u in rows
    ]


@router.post("/users/{uid}/lock", status_code=204)
def lock(uid: int, data: Lock, admin: Admin, db: DbSession):
    user = locked_row(db, uid)
    if user.role == "admin" or user.password_hash == "!":
        raise HTTPException(403, "Không thể khóa quản trị viên hay tài khoản kỹ thuật")
    if user.locked != data.locked:
        user.locked = data.locked
        revoke(db, user)
        audit(db, "locked" if data.locked else "unlocked", admin.id, uid)
        db.commit()


@router.post("/users/{uid}/code")
def code(uid: int, admin: Admin, db: DbSession, response: Response):
    user = locked_row(db, uid)
    if user.locked or user.password_hash == "!" or not user.recovery_requested or admin.id == uid:
        raise HTTPException(409, "Cần yêu cầu hợp lệ và quản trị viên độc lập")
    raw = secrets.token_urlsafe(32)
    user.reset_digest = digest(raw)
    user.reset_until = int(time.time()) + 900
    user.recovery_requested = False
    audit(db, "code_issued", admin.id, uid)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"code": raw}


@router.get("/events")
def events(admin: Admin, db: DbSession, offset: int = Query(0, ge=0)):
    return db.scalars(
        select(SecurityEvent).order_by(SecurityEvent.id.desc()).offset(offset).limit(25)
    ).all()
