import json

from redis import Redis
from redis.exceptions import WatchError

from .auth_tokens import now

RACE_SECONDS = 5
LOGIN_WINDOW = 60


def session_key(sid: str) -> str:
    return f"campus:session:{sid}"


def session_state(account, pair: dict, expiry: int) -> dict:
    state = {
        "account_id": str(account.id), "role": account.role,
        "version": account.authorization_version, "expiry": expiry,
    }
    for purpose, (claims, _) in pair.items():
        state[purpose] = claims["jti"]
        state[f"{purpose}_expiry"] = claims["exp"]
    return state


def get_session(cache: Redis, sid: str) -> dict | None:
    raw = cache.get(session_key(sid))
    return json.loads(raw) if raw else None


def save_session(cache: Redis, sid: str, state: dict) -> None:
    cache.set(session_key(sid), json.dumps(state), exat=state["expiry"])


def update_session(
    cache: Redis, claims: dict, replacement: dict | None = None,
) -> str:
    key = session_key(claims["sid"])
    replay = f"campus:refresh-race:{claims['jti']}"
    while True:
        try:
            with cache.pipeline() as pipe:
                pipe.watch(key)
                raw = pipe.get(key)
                if not raw:
                    return "missing"
                state = json.loads(raw)
                if state["account_id"] != claims["sub"]:
                    return "missing"
                stale = replacement is not None and state["refresh"] != claims["jti"]
                if stale and pipe.exists(replay):
                    return "conflict"
                pipe.multi()
                for purpose in ("access", "refresh"):
                    expiry = state[f"{purpose}_expiry"]
                    if expiry > now():
                        pipe.set(f"campus:revoked:{state[purpose]}", "1", exat=expiry)
                if replacement is not None and not stale:
                    pipe.set(key, json.dumps(replacement), exat=state["expiry"])
                    pipe.set(replay, "1", ex=RACE_SECONDS)
                    result = "rotated"
                else:
                    pipe.delete(key)
                    result = "missing" if stale else "revoked"
                pipe.execute()
                return result
        except WatchError:
            continue


def login_delay(cache: Redis, keys: list[tuple[str, int]]) -> int:
    with cache.pipeline() as pipe:
        for key, _ in keys:
            pipe.incr(key)
            pipe.expire(key, LOGIN_WINDOW, nx=True)
            pipe.ttl(key)
        results = pipe.execute()
    return max(
        (max(1, ttl) for (_, limit), count, ttl in zip(keys, results[::3], results[2::3], strict=True)
         if count > limit),
        default=0,
    )
