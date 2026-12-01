from datetime import UTC, datetime
from uuid import uuid4

import jwt
from fastapi import Response

from .auth_config import AuthConfig

ACCESS_SECONDS = 600
SESSION_SECONDS = 7 * 86400
COOKIE_PATHS = {"access": "/api/v1", "refresh": "/api/v1/auth"}


def now() -> int:
    return int(datetime.now(UTC).timestamp())


def token_pair(config: AuthConfig, account: str, sid: str, expiry: int) -> dict:
    issued = now()
    pair = {}
    for purpose in COOKIE_PATHS:
        expires = min(expiry, issued + ACCESS_SECONDS) if purpose == "access" else expiry
        claims = {
            "iss": config.issuer, "aud": config.audience, "sub": account,
            "sid": sid, "jti": uuid4().hex, "purpose": purpose, "iat": issued, "exp": expires,
        }
        pair[purpose] = (claims, jwt.encode(claims, config.key, algorithm="HS256"))
    return pair


def decode(config: AuthConfig, value: str | None, purpose: str) -> dict | None:
    if not value:
        return None
    try:
        claims = jwt.decode(
            value, config.key, algorithms=["HS256"], issuer=config.issuer,
            audience=config.audience,
            options={"require": ["iss", "aud", "sub", "sid", "jti", "purpose", "iat", "exp"]},
        )
        if claims["purpose"] == purpose and all(
            isinstance(claims[key], str) and len(claims[key]) == size
            for key, size in (("sid", 32), ("jti", 32), ("sub", 36))
        ):
            return claims
    except jwt.InvalidTokenError:
        pass
    return None


def set_cookies(response: Response, config: AuthConfig, pair: dict) -> None:
    for purpose, (claims, token) in pair.items():
        response.set_cookie(
            f"campus_{purpose}", token, path=COOKIE_PATHS[purpose],
            max_age=max(0, claims["exp"] - now()), httponly=True,
            secure=config.secure, samesite="lax",
        )


def clear_cookies(response: Response, config: AuthConfig) -> None:
    for purpose, path in COOKIE_PATHS.items():
        response.delete_cookie(
            f"campus_{purpose}", path=path, httponly=True, secure=config.secure, samesite="lax",
        )
