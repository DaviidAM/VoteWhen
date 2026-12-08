"""Pydantic input schemas."""

from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator


class PollCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    weekdays: list[int] = Field(min_length=1)
    start_date: date
    end_date: date

    @field_validator("title")
    @classmethod
    def _strip_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title is empty")
        return v

    @field_validator("weekdays")
    @classmethod
    def _valid_days(cls, v: list[int]) -> list[int]:
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("weekday out of range 0..6")
        return sorted(set(v))

    @model_validator(mode="after")
    def _valid_range(self) -> "PollCreate":
        today = date.today()
        if self.start_date < today:
            raise ValueError("start_date is in the past")
        if self.end_date < self.start_date:
            raise ValueError("end_date is before start_date")
        if (self.end_date - self.start_date).days > 365:
            raise ValueError("maximum horizon is 365 days")
        return self


class VoteCreate(BaseModel):
    voter: str = Field(min_length=1, max_length=80)
    option_ids: list[int] = Field(min_length=1)
    emoji: str | None = Field(default=None, max_length=16)

    @field_validator("voter")
    @classmethod
    def _strip_voter(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name is required")
        return v

    @field_validator("emoji")
    @classmethod
    def _strip_emoji(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None
