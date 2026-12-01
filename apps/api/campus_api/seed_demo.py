import os
from datetime import time
from uuid import NAMESPACE_URL, uuid5

from argon2.exceptions import VerificationError
from sqlalchemy import func, select

from .auth_routes import hasher
from .main import engine
from .models import accounts, canonical_identifier, identifiers, summaries, timetable

FIXTURES = (
    ("student-a", "student", "SV001", 3.42, 54, "CS204"),
    ("student-b", "student", "SV002", 2.85, 36, "MA210"),
    ("lecturer", "lecturer", None, None, None, None),
    ("admin", "admin", None, None, None, None),
)


def seed() -> None:
    if engine is None:
        raise SystemExit("DATABASE_URL is required")
    passwords = {name: os.getenv("DEMO_" + name.upper().replace("-", "_") + "_PASSWORD", "")
                 for name, *_ in FIXTURES}
    if any(not 12 <= len(value) <= 1024 for value in passwords.values()):
        raise SystemExit("Set each DEMO_*_PASSWORD to 12–1024 characters")
    with engine.begin() as connection:
        for name, role, student_id, gpa, credits, course in FIXTURES:
            email = f"{name}@campus.example"
            owner = uuid5(NAMESPACE_URL, email)
            existing = connection.execute(
                select(accounts).where(accounts.c.id == owner).with_for_update()
            ).first()
            if existing:
                try:
                    same_password = hasher.verify(existing.password_hash, passwords[name])
                except VerificationError:
                    same_password = False
                if not same_password or existing.role != role or not existing.active:
                    connection.execute(accounts.update().where(accounts.c.id == owner).values(
                        password_hash=hasher.hash(passwords[name]), role=role, active=True,
                        authorization_version=accounts.c.authorization_version + 1, updated_at=func.now(),
                    ))
                continue
            connection.execute(accounts.insert().values(
                id=owner, role=role, email=email, active=True,
                password_hash=hasher.hash(passwords[name]), authorization_version=1,
            ))
            values = [(email, "email")]
            if student_id:
                values.append((student_id, "student_id"))
            connection.execute(identifiers.insert(), [
                {"canonical_value": canonical_identifier(value), "account_id": owner, "kind": kind}
                for value, kind in values
            ])
            if student_id:
                connection.execute(summaries.insert().values(
                    account_id=owner, gpa=gpa, earned_credits=credits,
                    required_graduation_credits=120, progress=credits / 120 * 100,
                ))
                connection.execute(timetable.insert().values(
                    id=uuid5(owner, course), account_id=owner, weekday=1,
                    start=time(8), end=time(9, 40), course_label=course, location="A2 · 304",
                ))


if __name__ == "__main__":
    seed()
