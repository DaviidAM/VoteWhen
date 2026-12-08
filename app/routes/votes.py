"""Vote and results routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.emojis import emoji_for_name
from app.models import Ballot, Poll, Vote
from app.routes.polls import get_poll_or_404, poll_options
from app.schemas import VoteCreate

router = APIRouter()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _normalize(voter: str) -> str:
    return voter.strip().lower()


@router.post("/api/polls/{poll_id}/vote")
def vote(poll_id: str, payload: VoteCreate, db: Session = Depends(get_db)):
    poll = db.get(Poll, poll_id)
    if poll is None:
        raise HTTPException(404, "poll not found")

    voter = _normalize(payload.voter)
    if not voter:
        raise HTTPException(422, "name is required")

    option_ids = {int(o) for o in payload.option_ids}
    valid = {o.id for o in poll_options(db, poll_id)}
    if not option_ids <= valid:
        raise HTTPException(422, "option does not belong to this poll")

    existing = db.scalar(
        select(Ballot.id).where(Ballot.poll_id == poll_id, Ballot.voter == voter).limit(1)
    )
    if existing is not None:
        raise HTTPException(409, "this name has already voted in this poll")

    emoji = payload.emoji or emoji_for_name(voter)

    try:
        db.add(Ballot(poll_id=poll_id, voter=voter, emoji=emoji, created_at=_now_iso()))
        for oid in sorted(option_ids):
            db.add(Vote(poll_id=poll_id, option_id=oid, voter=voter, created_at=_now_iso()))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "this name has already voted in this poll") from None

    return {"ok": True}


@router.get("/api/polls/{poll_id}/results")
def results(poll_id: str, db: Session = Depends(get_db)):
    poll = get_poll_or_404(db, poll_id)
    options = poll_options(db, poll_id)
    votes = list(db.scalars(select(Vote).where(Vote.poll_id == poll_id)).all())
    ballots = list(db.scalars(select(Ballot).where(Ballot.poll_id == poll_id)).all())
    emoji_by_voter = {
        ballot.voter: (ballot.emoji or emoji_for_name(ballot.voter))
        for ballot in ballots
    }

    names_by_option: dict[int, list[str]] = {o.id: [] for o in options}
    voters_by_option: dict[int, list[dict[str, str]]] = {o.id: [] for o in options}
    voters: set[str] = set()
    for v in votes:
        if v.option_id in names_by_option:
            names_by_option[v.option_id].append(v.voter)
            voters_by_option[v.option_id].append(
                {
                    "name": v.voter,
                    "emoji": emoji_by_voter.get(v.voter, emoji_for_name(v.voter)),
                }
            )
        voters.add(v.voter)

    return {
        "poll": {
            "id": poll.id,
            "title": poll.title,
            "weekdays": [int(w) for w in poll.weekdays.split(",") if w != ""],
            "start_date": poll.start_date,
            "end_date": poll.end_date,
        },
        "options": [
            {
                "id": o.id,
                "date": o.date,
                "label": o.label,
                "votes": len(names_by_option[o.id]),
                "names": sorted(names_by_option[o.id]),
                "voters": sorted(voters_by_option[o.id], key=lambda item: item["name"]),
            }
            for o in options
        ],
        "total_voters": len(voters),
    }


def voter_votes(db: Session, poll_id: str, voter: str) -> set[int]:
    """Option IDs voted by `voter` (the name is normalized here)."""
    stmt = select(Vote.option_id).where(
        Vote.poll_id == poll_id, Vote.voter == voter.strip().lower()
    )
    return set(db.scalars(stmt).all())
