from hashlib import sha256
from typing import Annotated
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.engine import Row
from sqlalchemy.exc import SQLAlchemyError

from .auth_config import auth_config
from .auth_sessions import (
    get_session,
    login_delay,
    save_session,
    session_state,
    update_session,
)
from .auth_tokens import (
    SESSION_SECONDS,
    clear_cookies,
    decode,
    now,
    set_cookies,
    token_pair,
)
from .models import accounts, canonical_identifier, identifiers

router = APIRouter(prefix="/api/v1/auth")
hasher = PasswordHasher()
dummy_hash = hasher.hash(uuid4().hex)
NO_STORE = {"Cache-Control": "no-store"}


class AuthError(Exception):
    def __init__(self, status: int, code: str, headers: dict | None = None):
        self.status = status
        self.code = code
        self.headers = headers or {}


def problem(status: int, code: str, headers: dict | None = None):
    raise AuthError(status, code, headers)


def unavailable():
    problem(503, "service_unavailable")


def unauthenticated():
    problem(401, "unauthenticated")


def dependencies(request: Request):
    from . import main

    config = auth_config()
    if config is None or main.engine is None or main.cache is None:
        unavailable()
    return config, main.engine, main.cache


def browser_origin(request: Request, config):
    if request.headers.get("origin") != config.origin:
        problem(403, "forbidden")


def account_by_id(engine, account_id: str):
    try:
        owner = UUID(account_id)
    except ValueError:
        unauthenticated()
    with engine.connect() as connection:
        return connection.execute(select(accounts).where(accounts.c.id == owner)).first()


def verified_session(request: Request, purpose: str):
    config, engine, cache = dependencies(request)
    claims = decode(config, request.cookies.get(f"campus_{purpose}"), purpose)
    if claims is None:
        unauthenticated()
    state = get_session(cache, claims["sid"])
    if not state or state["account_id"] != claims["sub"] or state["expiry"] <= now():
        unauthenticated()
    if purpose == "access" and (
        state["access"] != claims["jti"] or cache.exists(f"campus:revoked:{claims['jti']}")
    ):
        unauthenticated()
    account = account_by_id(engine, claims["sub"])
    if (
        not account or not account.active or account.role != state["role"]
        or account.authorization_version != state["version"]
    ):
        unauthenticated()
    return config, cache, claims, state, account


def current_account(request: Request):
    return verified_session(request, "access")[-1]


def require_role(role: str):
    def authorized(account: Annotated[Row, Depends(current_account)]):
        if account.role != role:
            problem(403, "forbidden")
        return account

    return authorized


class LoginInput(BaseModel):
    identifier: str = Field(min_length=1, max_length=320)
    password: str = Field(min_length=1, max_length=1024)


@router.post("/login")
async def login(request: Request):
    config, engine, cache = dependencies(request)
    browser_origin(request, config)
    if request.headers.get("content-type", "").split(";", 1)[0].strip() != "application/json":
        problem(422, "invalid_request")
    try:
        body = LoginInput.model_validate(await request.json())
    except (ValueError, ValidationError):
        problem(422, "invalid_request")
    return await run_login(request, config, engine, cache, body)


async def run_login(request, config, engine, cache, body):
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(check_credentials, request, config, engine, cache, body)


def check_credentials(request, config, engine, cache, body):
    identifier = canonical_identifier(body.identifier)
    source = request.client.host if request.client else "unknown"
    digest = sha256(f"{source}\0{identifier}".encode()).hexdigest()
    source_digest = sha256(source.encode()).hexdigest()
    keys = [(f"campus:login:pair:{digest}", 10), (f"campus:login:source:{source_digest}", 100)]
    delay = login_delay(cache, keys)
    if delay:
        problem(429, "try_again_later", {"Retry-After": str(delay)})
    with engine.connect() as connection:
        account = connection.execute(
            select(accounts)
            .join(identifiers, accounts.c.id == identifiers.c.account_id)
            .where(identifiers.c.canonical_value == identifier)
        ).first()
    try:
        password_ok = hasher.verify((account.password_hash if account else "") or dummy_hash, body.password)
    except (VerificationError, InvalidHashError):
        password_ok = False
    if not account or not account.active or account.pending_activation or not password_ok:
        problem(401, "invalid_credentials")
    cache.delete(keys[0][0])
    sid = uuid4().hex
    expiry = now() + SESSION_SECONDS
    pair = token_pair(config, str(account.id), sid, expiry)
    save_session(cache, sid, session_state(account, pair, expiry))
    response = JSONResponse({"role": account.role}, headers=NO_STORE)
    set_cookies(response, config, pair)
    return response


@router.post("/refresh")
def refresh(request: Request):
    config, _, _ = dependencies(request)
    browser_origin(request, config)
    config, cache, claims, state, account = verified_session(request, "refresh")
    pair = token_pair(config, str(account.id), claims["sid"], state["expiry"])
    result = update_session(cache, claims, session_state(account, pair, state["expiry"]))
    if result == "conflict":
        problem(409, "refresh_conflict")
    if result != "rotated":
        unauthenticated()
    response = Response(status_code=204, headers=NO_STORE)
    set_cookies(response, config, pair)
    return response


@router.post("/logout")
def logout(request: Request):
    config, _, cache = dependencies(request)
    browser_origin(request, config)
    claims = (
        decode(config, request.cookies.get("campus_refresh"), "refresh")
        or decode(config, request.cookies.get("campus_access"), "access")
    )
    if claims:
        update_session(cache, claims)
    response = Response(status_code=204, headers=NO_STORE)
    clear_cookies(response, config)
    return response


@router.get("/me")
def me(account: Annotated[Row, Depends(current_account)]):
    return JSONResponse({"role": account.role}, headers=NO_STORE)


def install_auth(app):
    app.include_router(router)

    @app.exception_handler(AuthError)
    async def auth_error(request: Request, exc: AuthError):
        return JSONResponse(
            {"code": exc.code}, status_code=exc.status, headers={**NO_STORE, **exc.headers},
        )

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(RedisError)
    async def dependency_error(request: Request, exc: Exception):
        return JSONResponse(
            {"code": "service_unavailable"}, status_code=503, headers=NO_STORE,
        )
