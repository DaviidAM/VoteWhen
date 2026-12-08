"""Poll creation routes and HTML pages."""

from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dates import WEEKDAYS, format_date_label, generate_options
from app.db import BASE_DIR, get_db
from app.emojis import EMOJIS
from app.ids import new_poll_id
from app.models import Option, Poll
from app.schemas import PollCreate

router = APIRouter()

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@router.post("/api/polls", status_code=201)
def create_poll(payload: PollCreate, db: Session = Depends(get_db)):
    dates = generate_options(payload.weekdays, payload.start_date, payload.end_date)
    if not dates:
        raise HTTPException(422, "no valid dates for the selected weekdays and range")

    poll_id = new_poll_id()
    while db.get(Poll, poll_id) is not None:
        poll_id = new_poll_id()

    poll = Poll(
        id=poll_id,
        title=payload.title,
        weekdays=",".join(str(d) for d in payload.weekdays),
        start_date=payload.start_date.isoformat(),
        end_date=payload.end_date.isoformat(),
        created_at=_now_iso(),
    )
    db.add(poll)
    for d in dates:
        db.add(Option(poll_id=poll_id, date=d.isoformat(), label=format_date_label(d)))
    db.commit()

    return {
        "id": poll_id,
        "url": f"/p/{poll_id}",
        "option_count": len(dates),
        "start_date": payload.start_date.isoformat(),
        "end_date": payload.end_date.isoformat(),
    }


def get_poll_or_404(db: Session, poll_id: str) -> Poll:
    poll = db.get(Poll, poll_id)
    if poll is None:
        raise HTTPException(404, "poll not found")
    return poll


def poll_options(db: Session, poll_id: str) -> list[Option]:
    stmt = select(Option).where(Option.poll_id == poll_id).order_by(Option.date)
    return list(db.scalars(stmt).all())


@router.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    today = date.today()
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "default_start_date": today.isoformat(),
            "default_end_date": (today + timedelta(days=30)).isoformat(),
            "today": today.isoformat(),
        },
    )


@router.get("/p/{poll_id}", response_class=HTMLResponse)
def poll_page(request: Request, poll_id: str, db: Session = Depends(get_db)):
    poll = db.get(Poll, poll_id)
    if poll is None:
        return templates.TemplateResponse(
            request, "not_found.html", {"poll_id": poll_id}, status_code=404
        )
    options = poll_options(db, poll_id)
    weekdays = [int(w) for w in poll.weekdays.split(",") if w != ""]
    return templates.TemplateResponse(
        request,
        "poll.html",
        {
            "poll": poll,
            "options": options,
            "weekdays": weekdays,
            "weekday_labels": [WEEKDAYS[w] for w in weekdays],
            "start_label": format_date_label(date.fromisoformat(poll.start_date)),
            "end_label": format_date_label(date.fromisoformat(poll.end_date)),
            "emojis": EMOJIS,
        },
    )
