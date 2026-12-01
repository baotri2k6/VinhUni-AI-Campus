from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.engine import Row
from sqlalchemy.exc import SQLAlchemyError

from .auth_routes import NO_STORE, dependencies, require_role, unavailable
from .models import summaries, timetable

router = APIRouter(prefix="/api/v1/student")


def section(data):
    return {"status": "empty"} if data is None else {"status": "ready", "data": data}


@router.get("/summary")
def summary(request: Request, account: Annotated[Row, Depends(require_role("student"))]):
    _, engine, _ = dependencies(request)
    result = {}
    try:
        with engine.connect() as connection:
            row = connection.execute(
                select(summaries).where(summaries.c.account_id == account.id)
            ).first()
        result.update(
            gpa=section(row.gpa if row else None),
            credits=section(
                {"earned": row.earned_credits, "required": row.required_graduation_credits}
                if row and row.earned_credits is not None
                and row.required_graduation_credits is not None else None
            ),
            graduationProgress=section(row.progress if row else None),
        )
    except SQLAlchemyError:
        result.update({key: {"status": "unavailable"} for key in
                       ("gpa", "credits", "graduationProgress")})
    try:
        with engine.connect() as connection:
            rows = connection.execute(
                select(timetable).where(timetable.c.account_id == account.id)
                .order_by(timetable.c.weekday, timetable.c.start, timetable.c.id)
            ).all()
        result["timetable"] = section([
            {"weekday": row.weekday, "start": row.start.isoformat(timespec="minutes"),
             "end": row.end.isoformat(timespec="minutes"), "course": row.course_label,
             "location": row.location}
            for row in rows
        ] or None)
    except SQLAlchemyError:
        result["timetable"] = {"status": "unavailable"}
    if all(value["status"] == "unavailable" for value in result.values()):
        unavailable()
    return JSONResponse(result, headers=NO_STORE)
