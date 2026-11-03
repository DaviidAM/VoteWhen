"""Rutas de voto, edición de votos, borrado y resultados."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Poll, Vote
from app.routes.polls import get_poll_or_404, poll_options
from app.schemas import DeleteVote, VoteCreate

router = APIRouter()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalize(voter: str) -> str:
    return voter.strip().lower()


@router.post("/api/polls/{poll_id}/vote")
def vote(poll_id: str, payload: VoteCreate, db: Session = Depends(get_db)):
    poll = db.get(Poll, poll_id)
    if poll is None:
        raise HTTPException(404, "encuesta no encontrada")
    voter = _normalize(payload.voter)
    if not voter:
        raise HTTPException(422, "nombre obligatorio")

    option_ids = {int(o) for o in payload.option_ids}
    valid = {o.id for o in poll_options(db, poll_id)}
    if not option_ids <= valid:
        raise HTTPException(422, "opción no pertenece a esta encuesta")

    # Editar = upsert: se borran los votos del votante que ya no están marcados.
    db.execute(delete(Vote).where(Vote.poll_id == poll_id, Vote.voter == voter))
    for oid in sorted(option_ids):
        db.add(Vote(poll_id=poll_id, option_id=oid, voter=voter, created_at=_now_iso()))
    db.commit()
    return {"ok": True}


@router.post("/api/polls/{poll_id}/delete-vote")
def delete_vote(poll_id: str, payload: DeleteVote, db: Session = Depends(get_db)):
    poll = db.get(Poll, poll_id)
    if poll is None:
        raise HTTPException(404, "encuesta no encontrada")
    voter = _normalize(payload.voter)
    if not voter:
        raise HTTPException(422, "nombre obligatorio")
    db.execute(delete(Vote).where(Vote.poll_id == poll_id, Vote.voter == voter))
    db.commit()
    return {"ok": True}


@router.get("/api/polls/{poll_id}/results")
def results(poll_id: str, db: Session = Depends(get_db)):
    poll = get_poll_or_404(db, poll_id)
    options = poll_options(db, poll_id)
    votes = list(db.scalars(select(Vote).where(Vote.poll_id == poll_id)).all())

    names_by_option: dict[int, list[str]] = {o.id: [] for o in options}
    voters: set[str] = set()
    for v in votes:
        if v.option_id in names_by_option:
            names_by_option[v.option_id].append(v.voter)
        voters.add(v.voter)

    return {
        "poll": {
            "id": poll.id,
            "title": poll.title,
            "weekdays": [int(w) for w in poll.weekdays.split(",") if w != ""],
            "max_date": poll.max_date,
        },
        "options": [
            {
                "id": o.id,
                "date": o.date,
                "label": o.label,
                "votes": len(names_by_option[o.id]),
                "names": sorted(names_by_option[o.id]),
            }
            for o in options
        ],
        "total_voters": len(voters),
    }


def voter_votes(db: Session, poll_id: str, voter: str) -> set[int]:
    """IDs de opción votados por `voter` (el nombre se normaliza aquí)."""
    stmt = select(Vote.option_id).where(
        Vote.poll_id == poll_id, Vote.voter == voter.strip().lower()
    )
    return set(db.scalars(stmt).all())
