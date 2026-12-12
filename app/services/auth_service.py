"""Authentication rules with plain inputs; persistence lives in app.db."""
from datetime import datetime, timedelta, timezone
import jwt
from app import db
from security import JWT_SECRET, hash_password, verify_password
from app.models import User, Recipe


class AuthError(Exception):
    def __init__(self, message, kind="validation"):
        super().__init__(message)
        self.kind = kind


def register_user(data):
    required = "username, email, and password are required"
    if not data:
        raise AuthError(required)
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = (data.get("password") or "").strip()
    if not username or not email or not password:
        raise AuthError(required)

    user = User(username=username, email=email, password_hash=hash_password(password))
    db.session.add(user)
    try:
        db.session.commit()
    except Exception:
        # likely a unique constraint violation on username/email
        db.session.rollback()
        raise AuthError("username or email already taken", "conflict") from None

    return {"id": user.id, "username": user.username, "email": user.email}


def authenticate_user(data):
    if not data:
        raise AuthError("username, and password are required")
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    if not username or not password:
        raise AuthError("username and password are required")
    user = User.query.filter_by(username=username).first()
    if not user or not verify_password(user.password_hash, password):
        raise AuthError("invalid username or password", "credentials")
    token = jwt.encode({
        "sub": str(user.id),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=60),
        "role": user.role,
    }, JWT_SECRET, algorithm="HS256")
    return {"message": "login successful", "user_id": user.id,
            "username": user.username, "role": user.role, "token": token}


def decode_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise AuthError("token has expired", "credentials") from None
    except jwt.InvalidTokenError:
        raise AuthError("invalid token", "credentials") from None


def reader_user_id(decoded):
    try:
        return int(decoded["sub"])
    except (KeyError, ValueError, TypeError):
        raise AuthError("invalid user id in token", "credentials") from None
