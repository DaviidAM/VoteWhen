"""Engine, session factory, declarative base, and lightweight migrations.

The database URL can be overridden with the ``VOTEWHEN_DB_URL`` environment
variable (the tests use an in-memory SQLite database).
"""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from app.emojis import emoji_for_name

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_DATA_DIR = Path.home() / ".data" / "votewhen"


class Base(DeclarativeBase):
    pass


def _build_engine():
    url = os.environ.get("VOTEWHEN_DB_URL")
    if url:
        if url in ("sqlite://", "sqlite:///:memory:"):
            return create_engine(
                url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
        connect_args: dict[str, object] = {"check_same_thread": False}
        if url.startswith("sqlite"):
            connect_args["timeout"] = 5
        return create_engine(url, connect_args=connect_args)
    data_dir = Path(os.environ.get("VOTEWHEN_DATA_DIR", DEFAULT_DATA_DIR))
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "votewhen.db"
    return create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False, "timeout": 5},
    )


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def migrate_schema(engine) -> None:
    """Bring databases created by older versions up to the current schema."""
    with engine.begin() as conn:
        tables = {
            row[0]
            for row in conn.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if "polls" not in tables:
            return

        columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(polls)").fetchall()
        }
        if "start_date" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE polls ADD COLUMN start_date VARCHAR(10) NOT NULL DEFAULT ''"
            )
            conn.exec_driver_sql(
                "UPDATE polls SET start_date = COALESCE("
                "(SELECT MIN(date) FROM options WHERE options.poll_id = polls.id), "
                "substr(created_at, 1, 10))"
            )
        if "end_date" not in columns and "max_date" in columns:
            conn.exec_driver_sql("ALTER TABLE polls RENAME COLUMN max_date TO end_date")

        if "ballots" in tables:
            ballot_columns = {
                row[1]
                for row in conn.exec_driver_sql("PRAGMA table_info(ballots)").fetchall()
            }
            if "emoji" not in ballot_columns:
                conn.exec_driver_sql(
                    "ALTER TABLE ballots ADD COLUMN emoji VARCHAR(16) NOT NULL DEFAULT ''"
                )
            if "votes" in tables:
                conn.exec_driver_sql(
                    "INSERT OR IGNORE INTO ballots (poll_id, voter, emoji, created_at) "
                    "SELECT poll_id, voter, '', MIN(created_at) FROM votes "
                    "GROUP BY poll_id, voter"
                )
            rows = conn.exec_driver_sql(
                "SELECT id, voter FROM ballots WHERE emoji IS NULL OR emoji = ''"
            ).fetchall()
            for ballot_id, voter in rows:
                conn.exec_driver_sql(
                    "UPDATE ballots SET emoji = ? WHERE id = ?",
                    (emoji_for_name(voter), ballot_id),
                )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
