"""Tarea 5 — GET /api/polls/{id}/results."""

import pytest


@pytest.fixture
def con_votos(client, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Beto", "option_ids": [options[0], options[1]]},
    )
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    return poll, options


def test_results_estructura(client, poll):
    r = client.get(f"/api/polls/{poll['id']}/results")
    assert r.status_code == 200
    data = r.json()
    assert set(data) == {"poll", "options", "total_voters"}
    assert data["poll"]["id"] == poll["id"]
    assert data["poll"]["title"] == "Quedada"
    assert data["poll"]["weekdays"] == [5, 6]
    assert data["poll"]["max_date"] == "2026-12-15"
    assert data["total_voters"] == 0
    opt = data["options"][0]
    assert set(opt) == {"id", "date", "label", "votes", "names"}
    assert opt["votes"] == 0
    assert opt["names"] == []


def test_results_votos_y_nombres(client, con_votos):
    poll, options = con_votos
    data = client.get(f"/api/polls/{poll['id']}/results").json()
    opts = {o["id"]: o for o in data["options"]}
    assert opts[options[0]]["votes"] == 2
    assert opts[options[0]]["names"] == ["ana", "beto"]
    assert opts[options[1]]["votes"] == 1
    assert opts[options[1]]["names"] == ["beto"]
    assert data["total_voters"] == 2


def test_results_labels_en_espanol(client, poll):
    data = client.get(f"/api/polls/{poll['id']}/results").json()
    label = data["options"][0]["label"]
    assert label.split(" ")[0] in {"Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"}


def test_results_encuesta_inexistente(client):
    r = client.get("/api/polls/xxxxxxx/results")
    assert r.status_code == 404


def test_results_ordenado_por_fecha(client, poll):
    data = client.get(f"/api/polls/{poll['id']}/results").json()
    fechas = [o["date"] for o in data["options"]]
    assert fechas == sorted(fechas)
