import csv
import re
from collections import Counter
from io import StringIO
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.engine import Row
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from .auth_routes import NO_STORE, browser_origin, dependencies, problem, require_role
from .models import accounts, canonical_identifier, identifiers, import_audits

router = APIRouter(prefix="/api/v1/admin/student-import")
Admin = Annotated[Row, Depends(require_role("admin"))]
MAX_BYTES = 128 * 1024
MAX_ROWS = 200
STUDENT_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")
EMAIL = re.compile(
    r"[A-Za-z0-9_+%-]+(?:\.[A-Za-z0-9_+%-]+)*@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}"
)


async def bounded_body(request: Request, limit: int) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            problem(413, "file_too_large")
        body.extend(chunk)
    return bytes(body)


def parse_csv(body: bytes) -> list[dict]:
    try:
        reader = csv.reader(StringIO(body.decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != ["student_id", "email"]:
            problem(422, "invalid_header")
        rows = []
        while True:
            line = reader.line_num + 1
            fields = next(reader, None)
            if fields is None:
                break
            if not fields or (len(fields) == 1 and not fields[0].strip()):
                continue
            if len(rows) >= MAX_ROWS:
                problem(422, "too_many_rows")
            student_id, email = (field.strip() for field in fields) if len(fields) == 2 else ("", "")
            valid = (
                STUDENT_ID.fullmatch(student_id) and len(email) <= 254 and EMAIL.fullmatch(email)
                and len(email.split("@", 1)[0]) <= 64
            )
            rows.append({
                "line": line, "studentId": student_id if len(student_id) <= 64 else "",
                "email": email if len(email) <= 254 else "", "status": "ready" if valid else "rejected",
                "reason": None if valid else "invalid_row",
            })
    except (csv.Error, UnicodeDecodeError):
        problem(422, "invalid_csv")
    if not rows:
        problem(422, "empty_csv")
    counts = Counter(
        canonical_identifier(row[key])
        for row in rows for key in ("studentId", "email") if row[key]
    )
    for row in rows:
        if row["status"] == "ready" and any(
            counts[canonical_identifier(row[key])] > 1 for key in ("studentId", "email")
        ):
            row.update(status="rejected", reason="duplicate_row")
    return rows


def classify(conn, row, keys):
    matches = conn.execute(
        select(identifiers, accounts.c.role, accounts.c.pending_activation)
        .join(accounts, accounts.c.id == identifiers.c.account_id)
        .where(identifiers.c.canonical_value.in_(keys))
    ).all()
    if not matches:
        return
    matches = {match.canonical_value: match for match in matches}
    student, email = (matches.get(key) for key in keys)
    if (
        student and email and student.account_id == email.account_id
        and student.role == "student" and student.kind == "student_id" and email.kind == "email"
    ):
        row.update(status="existing")
        if student.pending_activation:
            row["accountId"] = str(student.account_id)
    else:
        row.update(status="rejected", reason="identifier_conflict")


def process(engine, admin_id, body: bytes, confirm: bool):
    rows = parse_csv(body)
    with engine.begin() as conn:
        if confirm and conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(272647172)"))
        if confirm and conn.dialect.name == "sqlite":
            conn.exec_driver_sql("BEGIN IMMEDIATE")
        for row in rows:
            if row["status"] != "ready":
                continue
            keys = [canonical_identifier(row[key]) for key in ("studentId", "email")]
            classify(conn, row, keys)
            if not confirm or row["status"] != "ready":
                continue
            owner = uuid4()
            try:
                with conn.begin_nested():
                    conn.execute(accounts.insert().values(
                        id=owner, email=row["email"], student_id_display=row["studentId"],
                        role="student", active=False, pending_activation=True,
                        password_hash="", authorization_version=1,
                    ))
                    conn.execute(identifiers.insert(), [
                        {"account_id": owner, "kind": kind, "canonical_value": key}
                        for kind, key in zip(("student_id", "email"), keys, strict=True)
                    ])
            except IntegrityError:
                classify(conn, row, keys)
                if row["status"] == "ready":
                    raise
            else:
                row.update(status="created", accountId=str(owner))
        statuses = Counter(row["status"] for row in rows)
        counts = {status: statuses[status] for status in (
            ("created", "existing", "rejected") if confirm else ("ready", "existing", "rejected")
        )}
        result = {"counts": counts, "rows": rows}
        if confirm:
            batch = uuid4()
            conn.execute(import_audits.insert().values(id=batch, admin_id=admin_id, **counts))
            result["batchId"] = str(batch)
        else:
            for row in rows:
                row.pop("accountId", None)
    return JSONResponse(result, headers=NO_STORE)


@router.post("/preview")
@router.post("/confirm")
async def student_import(request: Request, admin: Admin):
    config, engine, _ = dependencies(request)
    browser_origin(request, config)
    if request.headers.get("content-type", "").split(";", 1)[0].strip() != "text/csv":
        problem(422, "invalid_csv")
    body = await bounded_body(request, MAX_BYTES)
    return await run_in_threadpool(
        process, engine, admin.id, body, request.url.path.endswith("/confirm"),
    )
