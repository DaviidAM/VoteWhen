"""Fixtures: in-memory SQLite database + test client."""

import os
from datetime import date, timedelta

os.environ["VOTEWHEN_DB_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, SessionLocal, engine
from app.models import Ballot, Option, Poll, Vote  # noqa: F401  (register tables)
from main import app


@pytest.fixture
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def today():
    return date.today()


def make_poll(
    client,
    title="Hangout",
    weekdays=(5, 6),
    start_date=None,
    end_date=None,
):
    today = date.today()
    start_date = start_date or today.isoformat()
    end_date = end_date or (today + timedelta(days=30)).isoformat()
    r = client.post(
        "/api/polls",
        json={
            "title": title,
            "weekdays": list(weekdays),
            "start_date": start_date,
            "end_date": end_date,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def poll(client):
    return make_poll(client)


@pytest.fixture
def options(db, poll):

    rows = db.query(Option).filter(Option.poll_id == poll["id"]).order_by(Option.date).all()
    return [o.id for o in rows]
