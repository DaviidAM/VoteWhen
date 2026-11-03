"""Generación de IDs de encuesta cortos y URL-safe."""

import secrets

ALPHABET = "abcdefghijkmnopqrstuvwxyz23456789"  # sin l/1/0/o -> sin confusiones


def new_poll_id(n: int = 10) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(n))
