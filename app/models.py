"""App models: Poll, Option, Vote, Ballot."""

from sqlalchemy import Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Poll(Base):
    __tablename__ = "polls"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    weekdays: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[str] = mapped_column(String(10), nullable=False)
    end_date: Mapped[str] = mapped_column(String(10), nullable=False)
    created_at: Mapped[str] = mapped_column(String(30), nullable=False)


class Option(Base):
    __tablename__ = "options"
    __table_args__ = (UniqueConstraint("poll_id", "date", name="uq_option_poll_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    poll_id: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    date: Mapped[str] = mapped_column(String(10), nullable=False)
    label: Mapped[str] = mapped_column(String(40), nullable=False)


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (
        UniqueConstraint("poll_id", "option_id", "voter", name="uq_vote_poll_option_voter"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    poll_id: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    option_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    voter: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    created_at: Mapped[str] = mapped_column(String(30), nullable=False)


class Ballot(Base):
    """One ballot per voter name per poll. Enforces one vote per name."""

    __tablename__ = "ballots"
    __table_args__ = (UniqueConstraint("poll_id", "voter", name="uq_ballot_poll_voter"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    poll_id: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    voter: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    emoji: Mapped[str] = mapped_column(
        String(16), nullable=False, default="", server_default=text("''")
    )
    created_at: Mapped[str] = mapped_column(String(30), nullable=False)
