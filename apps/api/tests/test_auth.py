from uuid import uuid4

import pytest
from fakeredis import FakeRedis
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from campus_api import main
from campus_api.auth_routes import hasher
from campus_api.models import accounts, identifiers, metadata, summaries

ORIGIN = "https://campus.example"
PASSWORD = "synthetic-test-password"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTH_SIGNING_KEY", uuid4().hex * 2)
    monkeypatch.setenv("AUTH_BROWSER_ORIGIN", ORIGIN)
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}")
    metadata.create_all(engine)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(main, "cache", FakeRedis())
    hashed = hasher.hash(PASSWORD)
    with engine.begin() as conn:
        for role, suffix, gpa in (
            ("student", "a", 3.42), ("student", "b", 2.85),
            ("lecturer", "l", None), ("admin", "x", None),
        ):
            owner = uuid4()
            email = f"{suffix}@campus.example"
            conn.execute(accounts.insert(), {
                "id": owner, "email": email, "password_hash": hashed, "active": True,
                "role": role, "authorization_version": 1,
            })
            conn.execute(identifiers.insert(), {
                "canonical_value": email, "account_id": owner, "kind": "email",
            })
            if role == "student":
                conn.execute(identifiers.insert(), {
                    "canonical_value": f"sv-{suffix}", "account_id": owner, "kind": "student_id",
                })
                conn.execute(summaries.insert(), {"account_id": owner, "gpa": gpa})
    with TestClient(main.app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        yield client
    engine.dispose()


def login(client, identifier, password=PASSWORD):
    return client.post("/api/v1/auth/login", json={"identifier": identifier, "password": password})


@pytest.mark.parametrize(("identifier", "gpa"), [
    (" SV-A ", 3.42), ("a@campus.example", 3.42),
    ("SV-B", 2.85), ("b@campus.example", 2.85),
])
def test_owned_student_summary(api, identifier, gpa):
    assert api.get("/api/v1/student/summary").status_code == 401
    response = login(api, identifier)
    assert response.status_code == 200
    assert all("HttpOnly" in cookie and "Secure" in cookie
               for cookie in response.headers.get_list("set-cookie"))
    assert len(response.headers.get_list("set-cookie")) == 2
    summary = api.get("/api/v1/student/summary").json()
    assert summary["gpa"] == {"status": "ready", "data": gpa}
    assert summary["timetable"] == {"status": "empty"}


@pytest.mark.parametrize(("identifier", "expected"), [
    ("sv-a", (200, 403, 403)),
    ("l@campus.example", (403, 204, 403)),
    ("x@campus.example", (403, 403, 204)),
])
def test_role_matrix(api, identifier, expected):
    assert login(api, identifier).status_code == 200
    paths = ("student/summary", "lecturer/home", "admin/home")
    assert tuple(api.get(f"/api/v1/{path}").status_code for path in paths) == expected


def test_rotate_and_revoke_session(api):
    assert login(api, "sv-a").status_code == 200
    old_refresh = api.cookies.get("campus_refresh")
    old_access = api.cookies.get("campus_access")
    assert api.post("/api/v1/auth/refresh").status_code == 204
    assert api.cookies.get("campus_refresh") != old_refresh
    with TestClient(main.app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as previous:
        previous.cookies.set("campus_refresh", old_refresh)
        previous.cookies.set("campus_access", old_access)
        assert previous.get("/api/v1/auth/me").status_code == 401
        assert previous.post("/api/v1/auth/refresh").status_code == 409
    assert api.get("/api/v1/auth/me").status_code == 200
    assert api.post("/api/v1/auth/logout").status_code == 204
    assert api.get("/api/v1/student/summary").status_code == 401


@pytest.mark.parametrize("change", [{"role": "admin"}, {"active": False}])
def test_account_change_invalidates_session(api, change):
    assert login(api, "sv-a").status_code == 200
    with main.engine.begin() as conn:
        conn.execute(accounts.update().where(accounts.c.email == "a@campus.example").values(
            authorization_version=accounts.c.authorization_version + 1, **change,
        ))
    assert api.get("/api/v1/auth/me").status_code == 401
    assert api.post("/api/v1/auth/refresh").status_code == 401


def test_login_failures_and_throttle(api, monkeypatch):
    unknown = login(api, "unknown")
    wrong = login(api, "sv-a", "wrong")
    with main.engine.begin() as conn:
        conn.execute(accounts.update().where(accounts.c.email == "a@campus.example").values(
            active=False, authorization_version=accounts.c.authorization_version + 1,
        ))
    inactive = login(api, "sv-a")
    assert unknown.status_code == wrong.status_code == inactive.status_code == 401
    assert unknown.json() == wrong.json() == inactive.json()
    assert not inactive.headers.get_list("set-cookie")
    rejected = api.post("/api/v1/auth/logout", headers={"Origin": "https://another.example"})
    assert rejected.status_code == 403
    for _ in range(9):
        assert login(api, "unknown").status_code == 401
    throttled = login(api, "unknown")
    assert throttled.status_code == 429
    assert int(throttled.headers["Retry-After"]) > 0
    monkeypatch.setattr(main, "cache", None)
    assert api.get("/api/v1/student/summary").status_code == 503
