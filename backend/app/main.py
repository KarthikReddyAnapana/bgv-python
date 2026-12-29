import hashlib
import hmac
import logging
import time
from contextlib import asynccontextmanager
from functools import lru_cache
from datetime import datetime, timezone
# Imports Optional from typing.
from typing import Optional

# Imports Depends, FastAPI, Query, status from fastapi.
from fastapi import Depends, FastAPI, Query, status
# Imports RequestValidationError from fastapi.exceptions.
from fastapi.exceptions import RequestValidationError
# Imports CORSMiddleware from fastapi.middleware.cors.
from fastapi.middleware.cors import CORSMiddleware
# Imports JSONResponse from fastapi.responses.
from fastapi.responses import JSONResponse
# Imports to_camel from pydantic.alias_generators.
from pydantic.alias_generators import to_camel
# Imports func from sqlalchemy.
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import func
# Imports IntegrityError from sqlalchemy.exc.
from sqlalchemy.exc import IntegrityError
# Imports Session, select from sqlmodel.
from sqlmodel import Session, select

from .config import settings
# Imports get_session, init_db from database.
from .database import get_session, init_db
# Imports BgvRequest, BgvRequestHistory, BgvRequestIn, BulkStatusUpdate, LoginRequest, User, UserCreate from models.
from .models import (
    BgvRequest,
    BgvRequestHistory,
    BgvRequestIn,
    BulkStatusUpdate,
    LoginRequest,
    User,
    UserCreate,
)
# Imports ApiError, create_token, hash_password, require_auth, require_roles, verify_password from security.
from .security import ApiError, create_token, hash_password, require_auth, require_roles, verify_password

# Stores logging.getLogger(__name__) in logger.
logger = logging.getLogger(__name__)
# Stores ('PMO_ADMIN', 'SUPER_ADMIN') in ADMIN_ROLES.
ADMIN_ROLES = ("PMO_ADMIN", "SUPER_ADMIN")
# Stores ('PM', 'PMO_ADMIN', 'SUPER_ADMIN') in ALL_ROLES.
ALL_ROLES = ("PM", "PMO_ADMIN", "SUPER_ADMIN")
LOGIN_RATE_LIMIT_SCRIPT = """
local count = redis.call("INCR", KEYS[1])
if count == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end
return {count, redis.call("TTL", KEYS[1])}
"""


@lru_cache(maxsize=4)
def _get_redis_client(redis_url: str) -> Redis:
    return Redis.from_url(
        redis_url,
        socket_connect_timeout=2,
        socket_timeout=2,
        health_check_interval=30,
    )


def _consume_login_attempt(email: str) -> tuple[int, int]:
    redis_url = settings.redis_url
    if not redis_url or not redis_url.strip():
        logger.error("Login rate limiter is not configured")
        raise ApiError(503, "Login protection is not configured. Please contact the service administrator.")

    email_digest = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        email.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    key = f"auth:login:email:{email_digest}"
    try:
        count, ttl = _get_redis_client(redis_url).eval(
            LOGIN_RATE_LIMIT_SCRIPT,
            1,
            key,
            settings.login_rate_window_seconds,
        )
    except (RedisError, ValueError):
        logger.error("Login rate limiter is unavailable")
        raise ApiError(503, "Login protection is temporarily unavailable. Please try again later.")
    return int(count), max(int(ttl), 1)


@asynccontextmanager
# Defines the asynchronous lifespan function; arguments: app.
async def lifespan(app: FastAPI):
    # Executes init_db().
    init_db()
    # Evaluates (yield).
    yield


# Stores FastAPI(title='BGV Service', lifespan=lifespan) in app.
app = FastAPI(title="BGV Service", lifespan=lifespan)

# Executes app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=['*'], allow_headers=['*'].
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
# Defines the health check function; arguments: none.
def health_check():
    # Returns {'status': 'ok'} to the caller.
    return {"status": "ok"}


# Defines the now iso function; arguments: none.
def _now_iso() -> str:
    # Returns datetime.now(timezone.utc).isoformat() to the caller.
    return datetime.now(timezone.utc).isoformat()


# Defines the ok function; arguments: data, message.
def ok(data=None, message: Optional[str] = None, **extra):
    # Sets typed value {'success': True} on body.
    body: dict = {"success": True}
    # Checks the condition message is not None.
    if message is not None:
        # Stores message in body['message'].
        body["message"] = message
    # Checks the condition data is not None.
    if data is not None:
        # Stores data in body['data'].
        body["data"] = data
    # Executes body.update(extra).
    body.update(extra)
    # Returns body to the caller.
    return body


# Defines the apply function; arguments: data, target.
def _apply(data: BgvRequestIn, target: BgvRequest) -> None:
    # Stores data.ps_number in target.ps_number.
    target.ps_number = data.ps_number
    # Stores data.requested_by_name in target.requested_by_name.
    target.requested_by_name = data.requested_by_name
    # Stores data.rr_number in target.rr_number.
    target.rr_number = data.rr_number
    # Stores data.employee_type in target.employee_type.
    target.employee_type = data.employee_type
    # Stores data.candidate_id or None in target.candidate_id.
    target.candidate_id = data.candidate_id or None
    # Stores data.resource_name in target.resource_name.
    target.resource_name = data.resource_name
    # Stores data.resource_ps_no or None in target.resource_ps_no.
    target.resource_ps_no = data.resource_ps_no or None
    # Stores data.resource_type in target.resource_type.
    target.resource_type = data.resource_type
    # Stores data.geo_region in target.geo_region.
    target.geo_region = data.geo_region
    # Stores data.country in target.country.
    target.country = data.country
    # Stores data.status in target.status.
    target.status = data.status
    # Stores data.bgv_initiated_by in target.bgv_initiated_by.
    target.bgv_initiated_by = data.bgv_initiated_by
    # Stores data.comments_from_pmo in target.comments_from_pmo.
    target.comments_from_pmo = data.comments_from_pmo
    # Stores data.bgv_stopped_reason in target.bgv_stopped_reason.
    target.bgv_stopped_reason = data.bgv_stopped_reason
    # Stores data.onboarding_type in target.onboarding_type.
    target.onboarding_type = data.onboarding_type
    # Stores data.priority or 'NORMAL' in target.priority.
    target.priority = data.priority or "NORMAL"
    # Stores data.request_submitted_on.isoformat() in target.request_submitted_on.
    target.request_submitted_on = data.request_submitted_on.isoformat()
    # Stores data.user_role in target.user_role.
    target.user_role = data.user_role
    # Stores data.interim_date or None in target.interim_date.
    target.interim_date = data.interim_date or None
    # Stores data.interim_status or None in target.interim_status.
    target.interim_status = data.interim_status or None
    # Stores data.final_bgv_date or None in target.final_bgv_date.
    target.final_bgv_date = data.final_bgv_date or None
    # Stores data.final_bgv_status or None in target.final_bgv_status.
    target.final_bgv_status = data.final_bgv_status or None


# Defines the add snapshot function; arguments: session, request, action, actor.
def _add_snapshot(session: Session, request: BgvRequest, action: str, actor: User) -> None:
    # Stores request.model_dump(exclude={'id', 'created_by_user_id', 'created_at', 'updated_at'}) in fields.
    fields = request.model_dump(
        exclude={"id", "created_by_user_id", "created_at", "updated_at"}
    )
    # Executes session.add(BgvRequestHistory(**fields, bgv_request_id=request.id, action=action, actor_user_id=actor.id, created_at=request.created_at, sna.
    session.add(
        BgvRequestHistory(
            **fields,
            bgv_request_id=request.id,
            action=action,
            actor_user_id=actor.id,
            created_at=request.created_at,
            snapshot_at=int(time.time()),
        )
    )


# Defines the commit function; arguments: session, conflict_message.
def _commit(session: Session, conflict_message: str = "A request with this candidate or resource PS number already exists") -> None:
    # Attempts the enclosed operation and handles exceptions explicitly.
    try:
        session.commit()
    # Handles IntegrityError as exc and executes the recovery or reporting logic.
    # Handles IntegrityError and executes the recovery or reporting logic.
    except IntegrityError as exc:
        # Executes session.rollback().
        session.rollback()
        # Raises ApiError(409, conflict_message).
        raise ApiError(409, conflict_message) from exc


# Defines the request scope function; arguments: statement, user.
def _request_scope(statement, user: User):
    # Stores {'SYSTEM_ADMIN': 'SUPER_ADMIN', 'CLIENT_USER': 'PM'}.get(user.role, user.role) in role.
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(user.role, user.role)
    # Checks the condition role == 'PM'.
    if role == "PM":
        # Returns statement.where(BgvRequest.ps_number == user.ps_number) to the caller.
        return statement.where(BgvRequest.ps_number == user.ps_number)
    # Checks the condition role == 'PMO_ADMIN'.
    if role == "PMO_ADMIN":
        # Returns statement.where(BgvRequest.organization_id == user.organization_id) to the caller.
        return statement.where(BgvRequest.organization_id == user.organization_id)
    # Returns statement to the caller.
    return statement


# Defines the history scope function; arguments: statement, user.
def _history_scope(statement, user: User):
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(user.role, user.role)
    # Stores statement.join(BgvRequest, BgvRequest.id == BgvRequestHistory.bgv_request_id) in statement.
    statement = statement.join(BgvRequest, BgvRequest.id == BgvRequestHistory.bgv_request_id)
    if role == "PM":
        return statement.where(BgvRequest.ps_number == user.ps_number)
    if role == "PMO_ADMIN":
        return statement.where(BgvRequest.organization_id == user.organization_id)
    return statement


# Defines the can access request function; arguments: request, user.
def _can_access_request(request: BgvRequest, user: User) -> bool:
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(user.role, user.role)
    # Checks the condition role == 'SUPER_ADMIN'.
    if role == "SUPER_ADMIN":
        # Returns True to the caller.
        return True
    if role == "PMO_ADMIN":
        # Returns request.organization_id == user.organization_id to the caller.
        return request.organization_id == user.organization_id
    # Returns request.ps_number == user.ps_number to the caller.
    return request.ps_number == user.ps_number


# Defines the paged function; arguments: session, statement, count_statement, offset, limit.
def _paged(session: Session, statement, count_statement, offset: int, limit: int):
    # Stores session.exec(count_statement).one() in total.
    total = session.exec(count_statement).one()
    # Stores session.exec(statement.offset(offset).limit(limit)).all() in items.
    items = session.exec(statement.offset(offset).limit(limit)).all()
    # Returns ok(items, total=total, offset=offset, limit=limit) to the caller.
    return ok(items, total=total, offset=offset, limit=limit)


@app.post("/api/auth/login")
# Defines the login function; arguments: body, session.
def login(body: LoginRequest, session: Session = Depends(get_session)):
    normalized_email = body.email.strip().lower()
    attempt_count, retry_after = _consume_login_attempt(normalized_email)
    if attempt_count > settings.login_rate_limit:
        return JSONResponse(
            status_code=429,
            content={
                "success": False,
                "message": f"Too many login attempts. Please try again in {retry_after} seconds.",
                "timestamp": _now_iso(),
            },
            headers={"Retry-After": str(retry_after)},
        )

    # Stores session.exec(select(User).where(func.lower(User.email) == normalized_email)).first() in user.
    user = session.exec(select(User).where(func.lower(User.email) == normalized_email)).first()
    # Checks the condition user is None or not user.enabled or (not verify_password(body.password, user.password_hash)).
    if user is None or not user.enabled or not verify_password(body.password, user.password_hash):
        # Raises ApiError(401, 'Invalid email or password').
        raise ApiError(401, "Invalid email or password")
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(user.role, user.role)
    # Returns ok(data={'token': create_token(user), 'userId': user.id, 'email': user.email, 'fullName': user.full_name, 'role': role,  to the caller.
    return ok(
        data={
            "token": create_token(user),
            "userId": user.id,
            "email": user.email,
            "fullName": user.full_name,
            "role": role,
            "organizationId": user.organization_id,
            "candidateId": user.candidate_id,
            "psNumber": user.ps_number,
        }
    )


@app.post("/api/users", status_code=status.HTTP_201_CREATED)
# Defines the create user function; arguments: data, session, actor.
def create_user(
    data: UserCreate,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
):
    # Checks the condition data.role.value not in ('PM', 'PMO_ADMIN', 'SUPER_ADMIN').
    if data.role.value not in ("PM", "PMO_ADMIN", "SUPER_ADMIN"):
        # Raises ApiError(400, 'Unsupported user role').
        raise ApiError(400, "Unsupported user role")
    # Checks the condition actor.role == 'PMO_ADMIN' and data.role != 'PM'.
    if actor.role == "PMO_ADMIN" and data.role != "PM":
        # Raises ApiError(403, 'PMO Admins can only provision PM accounts').
        raise ApiError(403, "PMO Admins can only provision PM accounts")
    # Checks the condition data.role == 'PM' and (not data.ps_number).
    if data.role == "PM" and not data.ps_number:
        # Raises ApiError(400, 'PS Number is required for PM accounts').
        raise ApiError(400, "PS Number is required for PM accounts")
    # Checks the condition data.role != 'PM' and data.ps_number.
    if data.role != "PM" and data.ps_number:
        # Raises ApiError(400, 'PS Number can only be assigned to PM accounts').
        raise ApiError(400, "PS Number can only be assigned to PM accounts")
    # Checks the condition not actor.organization_id.
    if not actor.organization_id:
        # Raises ApiError(400, 'The provisioning account has no organization').
        raise ApiError(400, "The provisioning account has no organization")

    now = datetime.now(timezone.utc)
    # Stores User(email=data.email, password_hash=hash_password(data.password), first_name=data.first_name.strip(), last_name=data.la in user.
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        first_name=data.first_name.strip(),
        last_name=data.last_name.strip(),
        role=data.role.value,
        organization_id=actor.organization_id,
        ps_number=data.ps_number,
        enabled=True,
        created_at=now,
        updated_at=now,
    )
    # Executes session.add(user).
    session.add(user)
    # Executes _commit(session, 'Email or PS Number already exists').
    _commit(session, "Email or PS Number already exists")
    # Executes session.refresh(user).
    session.refresh(user)
    # Returns ok(data={'userId': user.id, 'email': user.email, 'fullName': user.full_name, 'role': user.role, 'organizationId': user.o to the caller.
    return ok(
        data={
            "userId": user.id,
            "email": user.email,
            "fullName": user.full_name,
            "role": user.role,
            "organizationId": user.organization_id,
            "psNumber": user.ps_number,
            "enabled": user.enabled,
        },
        message="User created successfully",
    )


@app.get("/api/users")
# Defines the get users function; arguments: session, actor, offset, limit.
def get_users(
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    # Stores select(User) in statement.
    statement = select(User)
    # Stores select(func.count()).select_from(User) in count_statement.
    count_statement = select(func.count()).select_from(User)
    # Checks the condition actor.role != 'SUPER_ADMIN'.
    if actor.role != "SUPER_ADMIN":
        # Stores statement.where(User.organization_id == actor.organization_id) in statement.
        statement = statement.where(User.organization_id == actor.organization_id)
        # Stores count_statement.where(User.organization_id == actor.organization_id) in count_statement.
        count_statement = count_statement.where(User.organization_id == actor.organization_id)
    # Stores session.exec(statement.order_by(User.created_at.desc()).offset(offset).limit(limit)).all() in users.
    users = session.exec(statement.order_by(User.created_at.desc()).offset(offset).limit(limit)).all()
    # Stores [{'userId': user.id, 'email': user.email, 'fullName': user.full_name, 'role': {'SYSTEM_ADMIN': 'SUPER_ADMIN', 'CLIENT_US in data.
    data = [
        {
            "userId": user.id,
            "email": user.email,
            "fullName": user.full_name,
            "role": {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(user.role, user.role),
            "organizationId": user.organization_id,
            "psNumber": user.ps_number,
            "enabled": user.enabled,
        }
        for user in users
    ]
    # Returns ok(data, total=session.exec(count_statement).one(), offset=offset, limit=limit) to the caller.
    return ok(data, total=session.exec(count_statement).one(), offset=offset, limit=limit)


@app.post("/api/bgv-requests", status_code=status.HTTP_201_CREATED)
# Defines the create request function; arguments: data, session, actor.
def create_request(
    data: BgvRequestIn,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
):
    # Stores {'SYSTEM_ADMIN': 'SUPER_ADMIN', 'CLIENT_USER': 'PM'}.get(actor.role, actor.role) in role.
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(actor.role, actor.role)
    # Checks the condition role == 'PM' and data.ps_number != actor.ps_number.
    if role == "PM" and data.ps_number != actor.ps_number:
        # Raises ApiError(403, 'You can only create requests for your own PS Number').
        raise ApiError(403, "You can only create requests for your own PS Number")
    if not actor.organization_id:
        # Raises ApiError(400, 'The account has no organization').
        raise ApiError(400, "The account has no organization")

    # Stores BgvRequest(organization_id=actor.organization_id, created_by_user_id=actor.id) in request.
    request = BgvRequest(organization_id=actor.organization_id, created_by_user_id=actor.id)
    # Executes _apply(data, request).
    _apply(data, request)
    # Stores int(time.time()) in now.
    now = int(time.time())
    # Stores now in request.created_at.
    request.created_at = now
    # Stores now in request.updated_at.
    request.updated_at = now
    # Executes session.add(request).
    session.add(request)
    # Executes _add_snapshot(session, request, 'CREATE', actor).
    _add_snapshot(session, request, "CREATE", actor)
    # Executes _commit(session).
    _commit(session)
    # Executes session.refresh(request).
    session.refresh(request)
    # Returns ok(request, 'BGV Request created successfully') to the caller.
    return ok(request, "BGV Request created successfully")


@app.put("/api/bgv-requests/{request_id}")
# Defines the update request function; arguments: request_id, data, session, actor.
def update_request(
    request_id: str,
    data: BgvRequestIn,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
):
    # Stores session.get(BgvRequest, request_id) in request.
    request = session.get(BgvRequest, request_id)
    # Checks the condition request is None.
    if request is None:
        # Raises ApiError(404, 'BGV Request not found').
        raise ApiError(404, "BGV Request not found")
    # Checks the condition not _can_access_request(request, actor).
    if not _can_access_request(request, actor):
        raise ApiError(404, "BGV Request not found")
    # Checks the condition data.ps_number != request.ps_number.
    if data.ps_number != request.ps_number:
        # Raises ApiError(400, 'The request PS Number cannot be changed').
        raise ApiError(400, "The request PS Number cannot be changed")
    _apply(data, request)
    # Stores int(time.time()) in request.updated_at.
    request.updated_at = int(time.time())
    session.add(request)
    # Executes _add_snapshot(session, request, 'UPDATE', actor).
    _add_snapshot(session, request, "UPDATE", actor)
    _commit(session)
    session.refresh(request)
    # Returns ok(request, 'BGV Request updated successfully') to the caller.
    return ok(request, "BGV Request updated successfully")


@app.post("/api/bgv-requests/bulk-status")
# Defines the bulk update status function; arguments: data, session, actor.
def bulk_update_status(
    data: BulkStatusUpdate,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
):
    # Checks the condition data.status.value == 'ON_HOLD' and (not (data.stopped_reason or '').strip()).
    if data.status.value == "ON_HOLD" and not (data.stopped_reason or "").strip():
        # Raises ApiError(400, 'Stopped reason is required for BGV Stopped').
        raise ApiError(400, "Stopped reason is required for BGV Stopped")
    # Checks the condition len(set(data.request_ids)) != len(data.request_ids).
    if len(set(data.request_ids)) != len(data.request_ids):
        # Raises ApiError(400, 'Duplicate request IDs are not allowed').
        raise ApiError(400, "Duplicate request IDs are not allowed")

    # Stores session.exec(_request_scope(select(BgvRequest).where(BgvRequest.id.in_(data.request_ids)), actor)).all() in records.
    records = session.exec(
        _request_scope(select(BgvRequest).where(BgvRequest.id.in_(data.request_ids)), actor)
    ).all()
    # Checks the condition len(records) != len(data.request_ids).
    if len(records) != len(data.request_ids):
        # Raises ApiError(404, 'One or more BGV Requests were not found').
        raise ApiError(404, "One or more BGV Requests were not found")

    # Stores _now_iso() in timestamp.
    timestamp = _now_iso()
    # Iterates over records and assigns each item to request.
    for request in records:
        # Stores data.status.value in request.status.
        request.status = data.status.value
        # Stores data.comment.strip() in comment.
        comment = data.comment.strip()
        # Stores (request.comments_from_pmo or '').rstrip() in existing.
        existing = (request.comments_from_pmo or "").rstrip()
        # Stores f'{existing}\n[{timestamp}] {comment}'.strip() in request.comments_from_pmo.
        request.comments_from_pmo = f"{existing}\n[{timestamp}] {comment}".strip()
        # Stores data.stopped_reason.strip() if data.status.value == 'ON_HOLD' else None in request.bgv_stopped_reason.
        request.bgv_stopped_reason = data.stopped_reason.strip() if data.status.value == "ON_HOLD" else None
        request.updated_at = int(time.time())
        session.add(request)
        # Executes _add_snapshot(session, request, 'STATUS_CHANGE', actor).
        _add_snapshot(session, request, "STATUS_CHANGE", actor)
    _commit(session)
    # Returns ok({'updated': len(records)}, 'Requests updated successfully') to the caller.
    return ok({"updated": len(records)}, "Requests updated successfully")


@app.get("/api/bgv-requests")
# Defines the get all function; arguments: session, actor, offset, limit.
def get_all(
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    # Stores _request_scope(select(BgvRequest).order_by(BgvRequest.created_at.desc()), actor) in statement.
    statement = _request_scope(select(BgvRequest).order_by(BgvRequest.created_at.desc()), actor)
    # Stores _request_scope(select(func.count()).select_from(BgvRequest), actor) in count_statement.
    count_statement = _request_scope(select(func.count()).select_from(BgvRequest), actor)
    # Returns _paged(session, statement, count_statement, offset, limit) to the caller.
    return _paged(session, statement, count_statement, offset, limit)


@app.get("/api/bgv-requests/ps/{ps_number}")
# Defines the get by ps function; arguments: ps_number, session, actor, offset, limit.
def get_by_ps(
    ps_number: str,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(actor.role, actor.role)
    # Checks the condition role == 'PM' and ps_number != actor.ps_number.
    if role == "PM" and ps_number != actor.ps_number:
        # Raises ApiError(403, 'You can only view your own requests').
        raise ApiError(403, "You can only view your own requests")
    # Stores _request_scope(select(BgvRequest).where(BgvRequest.ps_number == ps_number).order_by(BgvRequest.created_at.desc()), actor in statement.
    statement = _request_scope(
        select(BgvRequest).where(BgvRequest.ps_number == ps_number).order_by(BgvRequest.created_at.desc()),
        actor,
    )
    # Stores _request_scope(select(func.count()).select_from(BgvRequest).where(BgvRequest.ps_number == ps_number), actor) in count_statement.
    count_statement = _request_scope(
        select(func.count()).select_from(BgvRequest).where(BgvRequest.ps_number == ps_number),
        actor,
    )
    return _paged(session, statement, count_statement, offset, limit)


# Defines the history response function; arguments: session, actor, where_clause, offset, limit.
def _history_response(
    session: Session,
    actor: User,
    where_clause,
    offset: int,
    limit: int,
):
    # Stores _history_scope(select(BgvRequestHistory).where(where_clause), actor) in statement.
    statement = _history_scope(select(BgvRequestHistory).where(where_clause), actor)
    # Stores _history_scope(select(func.count()).select_from(BgvRequestHistory).where(where_clause), actor) in count_statement.
    count_statement = _history_scope(
        select(func.count()).select_from(BgvRequestHistory).where(where_clause),
        actor,
    )
    # Stores statement.order_by(func.coalesce(BgvRequestHistory.snapshot_at, BgvRequestHistory.created_at).desc()) in statement.
    statement = statement.order_by(
        func.coalesce(BgvRequestHistory.snapshot_at, BgvRequestHistory.created_at).desc()
    )
    return _paged(session, statement, count_statement, offset, limit)


@app.get("/api/bgv-requests/history/ps/{ps_number}")
# Defines the history by ps function; arguments: ps_number, session, actor, offset, limit.
def history_by_ps(
    ps_number: str,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    role = {"SYSTEM_ADMIN": "SUPER_ADMIN", "CLIENT_USER": "PM"}.get(actor.role, actor.role)
    if role == "PM" and ps_number != actor.ps_number:
        # Raises ApiError(403, 'You can only view your own request history').
        raise ApiError(403, "You can only view your own request history")
    # Returns _history_response(session, actor, BgvRequestHistory.ps_number == ps_number, offset, limit) to the caller.
    return _history_response(session, actor, BgvRequestHistory.ps_number == ps_number, offset, limit)


@app.get("/api/bgv-requests/history/resource-ps/{resource_ps_no}")
# Defines the history by resource ps function; arguments: resource_ps_no, session, actor, offset, limit.
def history_by_resource_ps(
    resource_ps_no: str,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    # Returns _history_response(session, actor, BgvRequestHistory.resource_ps_no == resource_ps_no, offset, limit) to the caller.
    return _history_response(
        session, actor, BgvRequestHistory.resource_ps_no == resource_ps_no, offset, limit
    )


@app.get("/api/bgv-requests/history/candidate/{candidate_id}")
# Defines the history by candidate function; arguments: candidate_id, session, actor, offset, limit.
def history_by_candidate(
    candidate_id: str,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    # Returns _history_response(session, actor, BgvRequestHistory.candidate_id == candidate_id, offset, limit) to the caller.
    return _history_response(
        session, actor, BgvRequestHistory.candidate_id == candidate_id, offset, limit
    )


@app.get("/api/bgv-requests/history/search/{term}")
# Defines the search history function; arguments: term, session, actor, offset, limit.
def search_history(
    term: str,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    # Stores f'%{term.lower()}%' in like.
    like = f"%{term.lower()}%"
    # Stores func.lower(BgvRequestHistory.ps_number).like(like) | func.lower(BgvRequestHistory.resource_name).like(like) | func.lower in where_clause.
    where_clause = (
        func.lower(BgvRequestHistory.ps_number).like(like)
        | func.lower(BgvRequestHistory.resource_name).like(like)
        | func.lower(BgvRequestHistory.candidate_id).like(like)
        | func.lower(BgvRequestHistory.status).like(like)
    )
    # Returns _history_response(session, actor, where_clause, offset, limit) to the caller.
    return _history_response(session, actor, where_clause, offset, limit)


@app.get("/api/bgv-requests/config/country-georegion-mapping")
# Defines the country georegion mapping function; arguments: _.
def country_georegion_mapping(_: User = Depends(require_auth)):
    # Returns ok(settings.country_map) to the caller.
    return ok(settings.country_map)


# Register this catch-all ID route after named routes such as config and history.
@app.get("/api/bgv-requests/{request_id}")
# Defines the get one function; arguments: request_id, session, actor.
def get_one(
    request_id: str,
    session: Session = Depends(get_session),
    actor: User = Depends(require_roles(*ALL_ROLES)),
):
    request = session.get(BgvRequest, request_id)
    # Checks the condition request is None or not _can_access_request(request, actor).
    if request is None or not _can_access_request(request, actor):
        raise ApiError(404, "BGV Request not found")
    # Returns ok(request) to the caller.
    return ok(request)


@app.exception_handler(ApiError)
# Defines the asynchronous handle api error function; arguments: request, exc.
async def _handle_api_error(request, exc: ApiError):
    # Returns JSONResponse(status_code=exc.status_code, content={'success': False, 'message': exc.message, 'timestamp': _now_iso()}) to the caller.
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": exc.message, "timestamp": _now_iso()},
    )


@app.exception_handler(RequestValidationError)
# Defines the asynchronous handle validation function; arguments: request, exc.
async def _handle_validation(request, exc: RequestValidationError):
    # Sets typed value {} on errors.
    errors: dict[str, str] = {}
    # Iterates over exc.errors() and assigns each item to err.
    for err in exc.errors():
        # Stores [part for part in err['loc'] if part != 'body'] in location.
        location = [part for part in err["loc"] if part != "body"]
        # Stores str(location[-1]) if location else 'request' in field.
        field = str(location[-1]) if location else "request"
        # Stores err['msg'] in errors[to_camel(field)].
        errors[to_camel(field)] = err["msg"]
    # Returns JSONResponse(status_code=400, content={'success': False, 'message': 'Validation failed', 'errors': errors, 'timestamp':  to the caller.
    return JSONResponse(
        status_code=400,
        content={"success": False, "message": "Validation failed", "errors": errors, "timestamp": _now_iso()},
    )


@app.exception_handler(Exception)
# Defines the asynchronous handle generic function; arguments: request, exc.
async def _handle_generic(request, exc: Exception):
    # Executes logger.exception('Unhandled request error').
    logger.exception("Unhandled request error")
    # Returns JSONResponse(status_code=500, content={'success': False, 'message': 'An unexpected error occurred', 'timestamp': _now_is to the caller.
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "An unexpected error occurred", "timestamp": _now_iso()},
    )
