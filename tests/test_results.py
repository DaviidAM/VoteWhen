"""GET /api/polls/{id}/results."""

import pytest

from app.emojis import emoji_for_name


@pytest.fixture
def with_votes(client, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Beto", "option_ids": [options[0], options[1]]},
    )
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    return poll, options


def test_results_structure(client, poll):
    r = client.get(f"/api/polls/{poll['id']}/results")
    assert r.status_code == 200
    data = r.json()
    assert set(data) == {"poll", "options", "total_voters"}
    assert data["poll"]["id"] == poll["id"]
    assert data["poll"]["title"] == "Hangout"
    assert data["poll"]["weekdays"] == [5, 6]
    assert data["poll"]["start_date"] == poll["start_date"]
    assert data["poll"]["end_date"] == poll["end_date"]
    assert data["total_voters"] == 0
    opt = data["options"][0]
    assert set(opt) == {"id", "date", "label", "votes", "names", "voters"}
    assert opt["votes"] == 0
    assert opt["names"] == []
    assert opt["voters"] == []


def test_results_votes_and_names(client, with_votes):
    poll, options = with_votes
    data = client.get(f"/api/polls/{poll['id']}/results").json()
    opts = {o["id"]: o for o in data["options"]}
    assert opts[options[0]]["votes"] == 2
    assert opts[options[0]]["names"] == ["ana", "beto"]
    assert opts[options[0]]["voters"] == [
        {"name": "ana", "emoji": emoji_for_name("ana")},
        {"name": "beto", "emoji": emoji_for_name("beto")},
    ]
    assert opts[options[1]]["votes"] == 1
    assert opts[options[1]]["names"] == ["beto"]
    assert opts[options[1]]["voters"] == [
        {"name": "beto", "emoji": emoji_for_name("beto")}
    ]
    assert data["total_voters"] == 2


def test_results_labels_in_english(client, poll):
    data = client.get(f"/api/polls/{poll['id']}/results").json()
    label = data["options"][0]["label"]
    assert label.split(" ")[0] in {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}


def test_results_missing_poll(client):
    r = client.get("/api/polls/xxxxxxx/results")
    assert r.status_code == 404


def test_results_sorted_by_date(client, poll):
    data = client.get(f"/api/polls/{poll['id']}/results").json()
    dates = [o["date"] for o in data["options"]]
    assert dates == sorted(dates)
