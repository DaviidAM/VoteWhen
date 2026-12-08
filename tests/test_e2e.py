"""End-to-end flow: create -> view -> vote -> results -> duplicate rejected."""

from datetime import date, timedelta


def _dates(days=30):
    start = date.today()
    end = start + timedelta(days=days)
    return start.isoformat(), end.isoformat()


def test_full_flow(client):
    start_date, end_date = _dates()
    r = client.post(
        "/api/polls",
        json={
            "title": "E2E hangout",
            "weekdays": [5, 6],
            "start_date": start_date,
            "end_date": end_date,
        },
    )
    assert r.status_code == 201
    created = r.json()
    poll_id = created["id"]
    assert created["url"] == f"/p/{poll_id}"
    assert created["option_count"] > 0
    assert created["start_date"] == start_date
    assert created["end_date"] == end_date

    page = client.get(f"/p/{poll_id}")
    assert page.status_code == 200
    assert "E2E hangout" in page.text

    res = client.get(f"/api/polls/{poll_id}/results").json()
    oids = [o["id"] for o in res["options"]]
    assert len(oids) == created["option_count"]

    v = client.post(
        f"/api/polls/{poll_id}/vote",
        json={"voter": "Ana", "option_ids": [oids[0], oids[1]]},
    )
    assert v.status_code == 200

    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["total_voters"] == 1
    assert res["options"][0]["votes"] == 1
    assert res["options"][1]["votes"] == 1
    assert res["poll"]["title"] == "E2E hangout"
    assert res["poll"]["start_date"] == start_date
    assert res["poll"]["end_date"] == end_date

    # A second ballot from the same name is rejected.
    duplicate = client.post(
        f"/api/polls/{poll_id}/vote",
        json={"voter": "ana", "option_ids": [oids[2]]},
    )
    assert duplicate.status_code == 409

    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["total_voters"] == 1
    assert res["options"][2]["votes"] == 0

    # A different name can still vote.
    v = client.post(
        f"/api/polls/{poll_id}/vote",
        json={"voter": "Beto", "option_ids": [oids[0]]},
    )
    assert v.status_code == 200
    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["total_voters"] == 2
    assert res["options"][0]["votes"] == 2


def test_option_count_reflects_range(client):
    start_date, end_date = _dates()
    created = client.post(
        "/api/polls",
        json={
            "title": "T",
            "weekdays": [5, 6],
            "start_date": start_date,
            "end_date": end_date,
        },
    ).json()
    res = client.get(f"/api/polls/{created['id']}/results").json()
    dates = [o["date"] for o in res["options"]]
    assert len(dates) == created["option_count"]
    assert all(start_date <= f <= end_date for f in dates)
