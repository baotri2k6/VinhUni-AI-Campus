from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select
from test_auth import api as api  # noqa: PLC0414
from test_auth import login

from campus_api import main
from campus_api.models import accounts, import_audits

IMPORT = "/api/v1/admin/student-import"
ISSUE = "/api/v1/admin/activation"
ACTIVATE = "/api/v1/auth/activate"
CSV = "student_id,email\nDemo-01,demo01@campus.example\n"
PASSWORD = "new-synthetic-password"


def submit(api, action="preview", csv=CSV):
    return api.post(f"{IMPORT}/{action}", content=csv, headers={"Content-Type": "text/csv"})


@pytest.mark.parametrize("body", [
    b"bad,email\n", b"student_id,email\xff", b'student_id,email\n"unterminated',
    b"x" * 131073, ("student_id,email\n" + "SV,x@campus.example\n" * 201).encode(),
])
def test_bad_csv(api, body):
    assert login(api, "x@campus.example").status_code == 200
    assert submit(api, csv=body).status_code in (413, 422)


def test_preview_and_confirmation(api):
    assert submit(api).status_code == 401
    login(api, "sv-a")
    assert submit(api).status_code == 403
    assert submit(api, "confirm").status_code == 403
    assert api.post(ISSUE, json={"accountId": "00000000-0000-0000-0000-000000000000"}).status_code == 403
    login(api, "x@campus.example")
    mixed = ("\ufeff" + CSV + " SV-A ,A@campus.example\nsv-b,bad@campus.example\n"
             "sv-c,b@campus.example\nsv-z,l@campus.example\n"
             "sv-x,dup@campus.example\nSV-X,other@campus.example\n\n")
    result = submit(api, csv=mixed.encode()).json()
    assert [row["status"] for row in result["rows"]] == [
        "ready", "existing", "rejected", "rejected", "rejected", "rejected", "rejected",
    ]
    with main.engine.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(accounts)) == 4
    result = submit(api, "confirm", mixed.encode()).json()
    assert result["counts"] == {"created": 1, "existing": 1, "rejected": 5}
    assert submit(api, "confirm").json()["counts"]["existing"] == 1
    with main.engine.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(import_audits)) == 2
        imported = conn.execute(select(accounts).where(accounts.c.email == "demo01@campus.example")).one()
        assert imported.student_id_display == "Demo-01"
        assert imported.pending_activation and not imported.active and imported.role == "student"


def test_concurrent_confirmation(api):
    login(api, "x@campus.example")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: submit(api, "confirm"), range(2)))
    assert [result.status_code for result in results] == [200, 200]
    assert sorted(result.json()["counts"]["created"] for result in results) == [0, 1]


def test_activation_lifecycle(api, monkeypatch):
    from campus_api import activation

    login(api, "x@campus.example")
    account = submit(api, "confirm").json()["rows"][0]["accountId"]
    assert login(api, "Demo-01", PASSWORD).status_code == 401
    assert api.post(ISSUE, json={"accountId": account}).json()["code"] == "delivery_unavailable"
    monkeypatch.setenv("DEMO_ACTIVATION_LINKS", "true")

    def issue():
        return api.post(ISSUE, json={"accountId": account}).json()["link"].split("#")[1]

    def activate(token):
        return api.post(ACTIVATE, json={"token": token, "password": PASSWORD})

    first = issue()
    second = issue()
    assert activate(first).json()["code"] == "activation_invalid"
    assert activate("x" * 43).json()["code"] == "activation_invalid"
    with monkeypatch.context() as clock:
        current = activation.now()
        clock.setattr(activation, "now", lambda: current + 86401)
        assert activate(second).json()["code"] == "activation_expired"
    third = issue()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(activate, [third, third]))
    assert sorted(result.status_code for result in results) == [204, 409]
    assert activate(third).json()["code"] == "activation_used"
    assert login(api, "Demo-01", PASSWORD).status_code == 200
    assert api.get("/api/v1/student/summary").status_code == 200


def test_activation_origin_and_rate_limit(api):
    body = {"token": "a" * 43, "password": PASSWORD}
    assert api.post(ACTIVATE, json=body, headers={"Origin": "https://other.example"}).status_code == 403
    for _ in range(20):
        assert api.post(ACTIVATE, json=body).status_code == 404
    blocked = api.post(ACTIVATE, json=body)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
