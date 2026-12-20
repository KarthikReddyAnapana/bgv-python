# Imports datetime, timedelta, timezone from datetime.
from datetime import datetime, timedelta, timezone
from typing import Optional

# Imports Depends from fastapi.
from fastapi import Depends
# Imports HTTPAuthorizationCredentials, HTTPBearer from fastapi.security.
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
# Imports JWTError, jwt from jose.
from jose import JWTError, jwt
# Imports CryptContext from passlib.context.
from passlib.context import CryptContext
from sqlalchemy import func
from sqlmodel import Session, select

from .config import settings
# Imports get_session from database.
from .database import get_session
# Imports User from models.
from .models import User

# Stores CryptContext(schemes=['bcrypt'], deprecated='auto') in _pwd.
_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
# Missing credentials go through ApiError so auth errors use the same JSON envelope as other errors.
# Stores HTTPBearer(auto_error=False) in _bearer.
_bearer = HTTPBearer(auto_error=False)


class ApiError(Exception):
    # Defines the init function; arguments: self, status_code, message.
    def __init__(self, status_code: int, message: str):
        # Stores status_code in self.status_code.
        self.status_code = status_code
        # Stores message in self.message.
        self.message = message


# Defines the hash password function; arguments: password.
def hash_password(password: str) -> str:
    # Returns _pwd.hash(password) to the caller.
    return _pwd.hash(password)


# Defines the verify password function; arguments: password, hashed.
def verify_password(password: str, hashed: str) -> bool:
    # Returns _pwd.verify(password, hashed) to the caller.
    return _pwd.verify(password, hashed)


# Defines the create token function; arguments: user.
def create_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    # Stores {'sub': user.email, 'userId': user.id, 'role': user.role, 'organizationId': user.organization_id, 'candidateId': user.ca in claims.
    claims = {
        "sub": user.email,
        "userId": user.id,
        "role": user.role,
        "organizationId": user.organization_id,
        "candidateId": user.candidate_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(milliseconds=settings.jwt_expiration_ms)).timestamp()),
    }
    # Returns jwt.encode(claims, settings.jwt_secret, algorithm='HS256') to the caller.
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")


# Defines the require auth function; arguments: credentials, session.
def require_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    session: Session = Depends(get_session),
) -> User:
    # Checks the condition credentials is None.
    if credentials is None:
        # Raises ApiError(401, 'Unauthorized').
        raise ApiError(401, "Unauthorized")
    try:
        # Stores jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=['HS256']) in payload.
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
    # Handles JWTError and executes the recovery or reporting logic.
    except JWTError:
        raise ApiError(401, "Unauthorized")
    # A valid signature is not enough: the token's email must still resolve to a stored user.
    # This dependency authenticates identity; it does not enforce role or organization access.
    # Stores payload.get('sub') or '' in email.
    email = payload.get("sub") or ""
    # Stores session.exec(select(User).where(func.lower(User.email) == email.lower())).first() in user.
    user = session.exec(select(User).where(func.lower(User.email) == email.lower())).first()
    # Checks the condition user is None or not user.enabled.
    if user is None or not user.enabled:
        raise ApiError(401, "Unauthorized")
    # Returns user to the caller.
    return user


# Defines the require roles function; arguments: none.
def require_roles(*roles: str):
    # Defines the require role function; arguments: user.
    def _require_role(user: User = Depends(require_auth)) -> User:
        # Normalize legacy database roles while the migration completes older deployments.
        role = {
            "SYSTEM_ADMIN": "SUPER_ADMIN",
            "CLIENT_USER": "PM",
        }.get(user.role, user.role)
        # Checks the condition role not in roles.
        if role not in roles:
            # Raises ApiError(403, 'Forbidden').
            raise ApiError(403, "Forbidden")
        return user

    # Returns _require_role to the caller.
    return _require_role
