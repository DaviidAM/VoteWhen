"""Engine, session factory y declarative base.

La URL de la BD se puede forzar con la variable de entorno ``QUEDADAS_DB_URL``
(los tests usan SQLite en memoria).
"""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_DATA_DIR = Path.home() / ".data" / "quedadas"


class Base(DeclarativeBase):
    pass


def _build_engine():
    url = os.environ.get("QUEDADAS_DB_URL")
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
    data_dir = Path(os.environ.get("QUEDADAS_DATA_DIR", DEFAULT_DATA_DIR))
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "quedadas.db"
    return create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False, "timeout": 5},
    )


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
