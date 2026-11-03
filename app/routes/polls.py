"""Rutas de creación de encuestas y páginas HTML."""

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dates import generar_options, label_fecha
from app.db import get_db
from app.ids import new_poll_id
from app.models import Option, Poll
from app.schemas import PollCreate

router = APIRouter()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@router.post("/api/polls", status_code=201)
def create_poll(payload: PollCreate, db: Session = Depends(get_db)):
    today = date.today()
    fechas = generar_options(payload.weekdays, today, payload.max_date)
    if not fechas:
        raise HTTPException(422, "no hay fechas válidas para los días seleccionados")

    poll_id = new_poll_id()
    while db.get(Poll, poll_id) is not None:
        poll_id = new_poll_id()

    poll = Poll(
        id=poll_id,
        title=payload.title,
        weekdays=",".join(str(d) for d in payload.weekdays),
        max_date=payload.max_date.isoformat(),
        created_at=_now_iso(),
    )
    db.add(poll)
    for f in fechas:
        db.add(Option(poll_id=poll_id, date=f.isoformat(), label=label_fecha(f)))
    db.commit()

    return {
        "id": poll_id,
        "url": f"/p/{poll_id}",
        "option_count": len(fechas),
    }


def get_poll_or_404(db: Session, poll_id: str) -> Poll:
    poll = db.get(Poll, poll_id)
    if poll is None:
        raise HTTPException(404, "encuesta no encontrada")
    return poll


def poll_options(db: Session, poll_id: str) -> list[Option]:
    stmt = select(Option).where(Option.poll_id == poll_id).order_by(Option.date)
    return list(db.scalars(stmt).all())
