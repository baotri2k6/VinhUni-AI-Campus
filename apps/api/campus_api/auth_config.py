import os
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class AuthConfig:
    key: str
    origin: str
    secure: bool
    issuer: str = "vinhuni-campus"
    audience: str = "vinhuni-web"


def auth_config() -> AuthConfig | None:
    key = os.getenv("AUTH_SIGNING_KEY", "")
    origin = os.getenv("AUTH_BROWSER_ORIGIN", "")
    try:
        url = urlsplit(origin)
    except ValueError:
        return None
    secure = url.scheme == "https"
    loopback = (
        url.scheme == "http"
        and url.hostname in {"127.0.0.1", "localhost", "::1"}
        and os.getenv("AUTH_ALLOW_LOOPBACK_HTTP") == "true"
    )
    if (
        len(key.encode()) < 32
        or not url.hostname
        or origin != f"{url.scheme}://{url.netloc}"
        or url.username is not None
        or not (secure or loopback)
    ):
        return None
    return AuthConfig(key, origin, secure)
