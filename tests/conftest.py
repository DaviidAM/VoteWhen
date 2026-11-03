"""Fixtures: BD SQLite en memoria + cliente de test."""

import os

os.environ["QUEDADAS_DB_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, SessionLocal, engine
from app.models import Option, Poll, Vote  # noqa: F401  (registrar tablas)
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
    from datetime import date

    return date.today()


def make_poll(client, title="Quedada", weekdays=(5, 6), max_date="2026-12-15"):
    r = client.post(
        "/api/polls",
        json={"title": title, "weekdays": list(weekdays), "max_date": max_date},
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def poll(client):
    return make_poll(client)


@pytest.fixture
def options(db, poll):
    from app.models import Option

    rows = db.query(Option).filter(Option.poll_id == poll["id"]).order_by(Option.date).all()
    return [o.id for o in rows]
