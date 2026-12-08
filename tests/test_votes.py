
from app.emojis import emoji_for_name
from app.models import Ballot
from tests.conftest import make_poll
from tests.helpers import voters, votes_by_option


def test_voting_requires_name(client, poll):
    r = client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "  ", "option_ids": []}
    )
    assert r.status_code == 422


def test_vote_multiple_options(client, db, poll, options):
    r = client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[0], options[1]]},
    )
    assert r.status_code == 200
    vbo = votes_by_option(db, poll["id"])
    assert vbo[options[0]] == ["ana"]
    assert vbo[options[1]] == ["ana"]
    assert voters(db, poll["id"]) == {"ana"}
    ballot = db.query(Ballot).filter(Ballot.poll_id == poll["id"]).one()
    assert ballot.emoji == emoji_for_name("ana")


def test_vote_stores_selected_emoji(client, db, poll, options):
    r = client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[0]], "emoji": "🦊"},
    )
    assert r.status_code == 200
    ballot = db.query(Ballot).filter(Ballot.poll_id == poll["id"]).one()
    assert ballot.emoji == "🦊"

    data = client.get(f"/api/polls/{poll['id']}/results").json()
    assert data["options"][0]["voters"] == [{"name": "ana", "emoji": "🦊"}]


def test_vote_defaults_emoji_from_name(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[0]]},
    )
    ballot = db.query(Ballot).filter(Ballot.poll_id == poll["id"]).one()
    assert ballot.emoji == emoji_for_name("ana")


def test_duplicate_vote_rejected(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    r = client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[1]]},
    )
    assert r.status_code == 409
    vbo = votes_by_option(db, poll["id"])
    assert vbo[options[0]] == ["ana"]
    assert vbo.get(options[1], []) == []
    assert voters(db, poll["id"]) == {"ana"}


def test_duplicate_name_case_insensitive(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    r = client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "ana", "option_ids": [options[0]]}
    )
    assert r.status_code == 409
    assert db.query(Ballot).filter(Ballot.poll_id == poll["id"]).count() == 1


def test_option_id_from_other_poll_rejected(client, poll, options):
    other = make_poll(client, title="other", weekdays=[5])
    r = client.post(
        f"/api/polls/{other['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[0]]},
    )
    assert r.status_code == 422


def test_vote_on_missing_poll(client):
    r = client.post("/api/polls/xxxxxxx/vote", json={"voter": "Ana", "option_ids": [1]})
    assert r.status_code == 404


def test_two_different_voters(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Beto", "option_ids": [options[0]]}
    )
    vbo = votes_by_option(db, poll["id"])
    assert sorted(vbo[options[0]]) == ["ana", "beto"]
    assert voters(db, poll["id"]) == {"ana", "beto"}
    assert db.query(Ballot).filter(Ballot.poll_id == poll["id"]).count() == 2


def test_empty_vote_rejected(client, poll):
    r = client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": []}
    )
    assert r.status_code == 422


def test_delete_vote_endpoint_removed(client, poll):
    r = client.post(f"/api/polls/{poll['id']}/delete-vote", json={"voter": "Ana"})
    assert r.status_code == 404
