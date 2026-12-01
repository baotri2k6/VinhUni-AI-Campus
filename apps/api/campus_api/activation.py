import os
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from .auth_routes import NO_STORE, browser_origin, dependencies, hasher, problem
from .auth_sessions import login_delay
from .auth_tokens import now
from .models import accounts, activation_tokens
from .student_import import Admin, bounded_body

router = APIRouter()
TOKEN_SECONDS = 24 * 60 * 60


class IssueInput(BaseModel):
    accountId: UUID


class ActivationInput(BaseModel):
    token: str = Field(pattern=r"^[a-zA-Z0-9_-]{43}$")
    password: str = Field(min_length=12, max_length=1024)


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


async def read_json(request, model):
    if request.headers.get("content-type", "").split(";", 1)[0].strip() != "application/json":
        problem(422, "invalid_request")
    try:
        return model.model_validate_json(await bounded_body(request, 16384))
    except ValidationError:
        problem(422, "invalid_request")


def locked_account(conn, owner):
    return conn.execute(select(accounts).where(accounts.c.id == owner).with_for_update()).first()


def pending(student):
    return student and student.role == "student" and student.pending_activation and not student.active


def issue_token(engine, origin, owner):
    token = token_urlsafe(32)
    with engine.begin() as conn:
        if conn.dialect.name == "sqlite":
            conn.exec_driver_sql("BEGIN IMMEDIATE")
        if not pending(locked_account(conn, owner)):
            problem(404, "pending_account_missing")
        timestamp = now()
        conn.execute(activation_tokens.update().where(
            activation_tokens.c.account_id == owner, activation_tokens.c.used_at.is_(None),
            activation_tokens.c.revoked_at.is_(None),
        ).values(revoked_at=timestamp))
        conn.execute(activation_tokens.insert().values(
            digest=digest(token), account_id=owner, expires_at=timestamp + TOKEN_SECONDS,
        ))
    return JSONResponse({"link": f"{origin}/activate#{token}"}, headers=NO_STORE)


@router.post("/api/v1/admin/activation")
async def issue(request: Request, admin: Admin):
    config, engine, _ = dependencies(request)
    browser_origin(request, config)
    if os.getenv("DEMO_ACTIVATION_LINKS") != "true":
        problem(409, "delivery_unavailable")
    body = await read_json(request, IssueInput)
    return await run_in_threadpool(issue_token, engine, config.origin, body.accountId)


def activate_account(engine, cache, source, body):
    delay = login_delay(cache, [(f"campus:activation:source:{digest(source)}", 20)])
    if delay:
        problem(429, "try_again_later", {"Retry-After": str(delay)})
    key = activation_tokens.c.digest == digest(body.token)
    with engine.begin() as conn:
        if conn.dialect.name == "sqlite":
            conn.exec_driver_sql("BEGIN IMMEDIATE")
        owner = conn.scalar(select(activation_tokens.c.account_id).where(key))
        if owner is None:
            problem(404, "activation_invalid")
        student = locked_account(conn, owner)
        token = conn.execute(select(activation_tokens).where(key)).first()
        if token is None or token.revoked_at is not None:
            problem(404, "activation_invalid")
        if token.used_at is not None:
            problem(409, "activation_used")
        timestamp = now()
        if token.expires_at <= timestamp:
            problem(410, "activation_expired")
        if not pending(student):
            problem(404, "activation_invalid")
        conn.execute(accounts.update().where(accounts.c.id == owner).values(
            password_hash=hasher.hash(body.password), active=True, pending_activation=False,
            authorization_version=accounts.c.authorization_version + 1, updated_at=func.now(),
        ))
        conn.execute(activation_tokens.update().where(key).values(used_at=timestamp))
    return Response(status_code=204, headers=NO_STORE)


@router.post("/api/v1/auth/activate")
async def activate(request: Request):
    config, engine, cache = dependencies(request)
    browser_origin(request, config)
    body = await read_json(request, ActivationInput)
    source = request.client.host if request.client else "unknown"
    return await run_in_threadpool(activate_account, engine, cache, source, body)
