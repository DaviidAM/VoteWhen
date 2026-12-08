"""Schema migration tests for databases created by older versions."""

import sqlite3

from sqlalchemy import create_engine

import app.models  # noqa: F401  (register tables)
from app.db import Base, migrate_schema
from app.emojis import emoji_for_name


def test_migrate_old_poll_schema(tmp_path):
    db_path = tmp_path / "old.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE polls (
            id VARCHAR(10) PRIMARY KEY,
            title VARCHAR(120) NOT NULL,
            weekdays VARCHAR(20) NOT NULL,
            max_date VARCHAR(10) NOT NULL,
            created_at VARCHAR(30) NOT NULL
        );
        CREATE TABLE options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id VARCHAR(10) NOT NULL,
            date VARCHAR(10) NOT NULL,
            label VARCHAR(40) NOT NULL
        );
        CREATE TABLE votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id VARCHAR(10) NOT NULL,
            option_id INTEGER NOT NULL,
            voter VARCHAR(80) NOT NULL,
            created_at VARCHAR(30) NOT NULL
        );
        INSERT INTO polls VALUES (
            'abc123', 'Old poll', '5,6', '2026-12-15', '2026-12-01T10:00:00+00:00'
        );
        INSERT INTO options VALUES (1, 'abc123', '2026-12-05', 'Sat 05 Dec 2026');
        INSERT INTO votes VALUES (
            1, 'abc123', 1, 'ana', '2026-12-01T10:00:00+00:00'
        );
        """
    )
    conn.commit()
    conn.close()

    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    migrate_schema(engine)

    with engine.connect() as conn:
        columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(polls)").fetchall()
        }
        assert "start_date" in columns
        assert "end_date" in columns
        row = conn.exec_driver_sql("SELECT start_date, end_date FROM polls").one()
        assert row == ("2026-12-05", "2026-12-15")
        ballots = conn.exec_driver_sql(
            "SELECT poll_id, voter, emoji FROM ballots"
        ).fetchall()
        assert ballots == [("abc123", "ana", emoji_for_name("ana"))]


def test_migrate_ballots_without_emoji(tmp_path):
    db_path = tmp_path / "old_ballots.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE polls (
            id VARCHAR(10) PRIMARY KEY,
            title VARCHAR(120) NOT NULL,
            weekdays VARCHAR(20) NOT NULL,
            max_date VARCHAR(10) NOT NULL,
            created_at VARCHAR(30) NOT NULL
        );
        CREATE TABLE options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id VARCHAR(10) NOT NULL,
            date VARCHAR(10) NOT NULL,
            label VARCHAR(40) NOT NULL
        );
        CREATE TABLE votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id VARCHAR(10) NOT NULL,
            option_id INTEGER NOT NULL,
            voter VARCHAR(80) NOT NULL,
            created_at VARCHAR(30) NOT NULL
        );
        CREATE TABLE ballots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id VARCHAR(10) NOT NULL,
            voter VARCHAR(80) NOT NULL,
            created_at VARCHAR(30) NOT NULL,
            UNIQUE(poll_id, voter)
        );
        INSERT INTO polls VALUES (
            'abc123', 'Old poll', '5,6', '2026-12-15', '2026-12-01T10:00:00+00:00'
        );
        INSERT INTO options VALUES (1, 'abc123', '2026-12-05', 'Sat 05 Dec 2026');
        INSERT INTO votes VALUES (
            1, 'abc123', 1, 'ana', '2026-12-01T10:00:00+00:00'
        );
        INSERT INTO ballots (poll_id, voter, created_at) VALUES (
            'abc123', 'ana', '2026-12-01T10:00:00+00:00'
        );
        """
    )
    conn.commit()
    conn.close()

    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    migrate_schema(engine)

    with engine.connect() as conn:
        columns = {
            row[1] for row in conn.exec_driver_sql("PRAGMA table_info(ballots)").fetchall()
        }
        assert "emoji" in columns
        row = conn.exec_driver_sql(
            "SELECT emoji FROM ballots WHERE voter = 'ana'"
        ).one()
        assert row[0] == emoji_for_name("ana")
