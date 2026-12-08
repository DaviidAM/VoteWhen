"""Generate short, URL-safe poll IDs."""

import secrets

ALPHABET = "abcdefghijkmnopqrstuvwxyz23456789"  # no l/1/0/o -> no confusion


def new_poll_id(n: int = 10) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(n))
