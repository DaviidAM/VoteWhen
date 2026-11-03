"""Punto de entrada: app FastAPI (API + HTML) para Quedadas."""

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db import BASE_DIR, engine
from app.models import Base
from app.routes.polls import router as polls_router
from app.routes.votes import router as votes_router

Base.metadata.create_all(engine)

app = FastAPI(title="Quedadas", version="0.1.0")
app.include_router(polls_router)
app.include_router(votes_router)

_static_dir = BASE_DIR / "static"
_static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.environ.get("QUEDADAS_HOST", "0.0.0.0"),
        port=int(os.environ.get("QUEDADAS_PORT", "8520")),
    )
