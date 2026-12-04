import os
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint, create_engine, event
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def uid() -> str:
    return uuid4().hex


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def stamp(value: datetime) -> str:
    return value.isoformat(timespec="seconds") + "Z"


load_dotenv(Path(__file__).resolve().parents[1] / ".env")
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./qwenqa.sqlite3"), pool_pre_ping=True, hide_parameters=True)
if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(engine, expire_on_commit=False)


def session():
    with SessionLocal() as db:
        yield db


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    account: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(160))


class Login(Base):
    __tablename__ = "logins"

    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires: Mapped[datetime] = mapped_column(index=True)


class CloudUsage(Base):
    __tablename__ = "cloud_usage"

    day: Mapped[date] = mapped_column(primary_key=True)
    requests: Mapped[int]


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    updated: Mapped[datetime] = mapped_column(default=now)


class Member(Base):
    __tablename__ = "members"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role: Mapped[str] = mapped_column(String(12))
    joined: Mapped[datetime] = mapped_column(default=now)


class Suite(Base):
    __tablename__ = "suites"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT(), "mysql"))
    points: Mapped[list] = mapped_column(JSON)
    types: Mapped[list] = mapped_column(JSON)
    cases: Mapped[list] = mapped_column(JSON)
    case_sequence: Mapped[int] = mapped_column(default=0)
    revision: Mapped[int] = mapped_column(default=1)
    work_report: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    updated: Mapped[datetime] = mapped_column(default=now)


class Version(Base):
    __tablename__ = "versions"
    __table_args__ = (UniqueConstraint("suite_id", "number"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    suite_id: Mapped[str] = mapped_column(ForeignKey("suites.id", ondelete="CASCADE"))
    number: Mapped[int]
    source: Mapped[str] = mapped_column(String(120))
    cases: Mapped[list] = mapped_column(JSON)
    report: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    base_report: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    created: Mapped[datetime] = mapped_column(default=now)


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    suite_id: Mapped[str] = mapped_column(ForeignKey("suites.id", ondelete="CASCADE"), index=True)
    revision: Mapped[int]
    suggestions: Mapped[list] = mapped_column(JSON)
    applied: Mapped[int | None]
    accepted: Mapped[list | None] = mapped_column(JSON(none_as_null=True))
