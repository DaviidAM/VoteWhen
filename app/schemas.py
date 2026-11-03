"""Schemas Pydantic de entrada."""

from datetime import date

from pydantic import BaseModel, Field, field_validator


class PollCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    weekdays: list[int] = Field(min_length=1)
    max_date: date

    @field_validator("title")
    @classmethod
    def _strip_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("título vacío")
        return v

    @field_validator("weekdays")
    @classmethod
    def _valid_days(cls, v: list[int]) -> list[int]:
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("weekday fuera de 0..6")
        return sorted(set(v))

    @field_validator("max_date")
    @classmethod
    def _valid_horizon(cls, v: date) -> date:
        if v < date.today():
            raise ValueError("max_date en el pasado")
        if (v - date.today()).days > 365:
            raise ValueError("horizonte máximo 365 días")
        return v


class VoteCreate(BaseModel):
    voter: str = Field(min_length=1, max_length=80)
    option_ids: list[int] = Field(default_factory=list)

    @field_validator("voter")
    @classmethod
    def _strip_voter(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("nombre obligatorio")
        return v


class DeleteVote(BaseModel):
    voter: str = Field(min_length=1, max_length=80)

    @field_validator("voter")
    @classmethod
    def _strip_voter(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("nombre obligatorio")
        return v
