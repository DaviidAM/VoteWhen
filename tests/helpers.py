"""Helpers compartidos por los tests."""


def votes_by_option(db, poll_id):
    """{option_id: [votantes]} para una encuesta."""
    from app.models import Vote

    out = {}
    for v in db.query(Vote).filter(Vote.poll_id == poll_id).all():
        out.setdefault(v.option_id, []).append(v.voter)
    return out


def voters(db, poll_id):
    from app.models import Vote

    return {v.voter for v in db.query(Vote).filter(Vote.poll_id == poll_id).all()}
