"""Tarea 8 — flujo end-to-end: crear -> ver -> votar -> resultados -> editar -> borrar."""

from datetime import date, timedelta


def test_flujo_completo(client):
    # 1. Crear
    max_date = (date.today() + timedelta(days=30)).isoformat()
    r = client.post(
        "/api/polls",
        json={"title": "Quedada E2E", "weekdays": [5, 6], "max_date": max_date},
    )
    assert r.status_code == 201
    created = r.json()
    poll_id = created["id"]
    assert created["url"] == f"/p/{poll_id}"
    assert created["option_count"] > 0

    # 2. Ver la página
    page = client.get(f"/p/{poll_id}")
    assert page.status_code == 200
    assert "Quedada E2E" in page.text

    # 3. Votar
    res = client.get(f"/api/polls/{poll_id}/results").json()
    oids = [o["id"] for o in res["options"]]
    assert len(oids) == created["option_count"]
    v = client.post(
        f"/api/polls/{poll_id}/vote",
        json={"voter": "Ana", "option_ids": [oids[0], oids[1]]},
    )
    assert v.status_code == 200

    # 4. Resultados
    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["total_voters"] == 1
    assert res["options"][0]["votes"] == 1
    assert res["options"][1]["votes"] == 1
    assert res["poll"]["title"] == "Quedada E2E"

    # 5. Editar (re-votar con el mismo nombre)
    v = client.post(
        f"/api/polls/{poll_id}/vote",
        json={"voter": "ana", "option_ids": [oids[0]]},
    )
    assert v.status_code == 200
    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["options"][0]["votes"] == 1
    assert res["options"][1]["votes"] == 0
    assert res["total_voters"] == 1

    # 6. Borrar el voto
    v = client.post(f"/api/polls/{poll_id}/delete-vote", json={"voter": "Ana"})
    assert v.status_code == 200
    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["options"][0]["votes"] == 0
    assert res["total_voters"] == 0


def test_flujo_con_dos_participantes(client):
    max_date = (date.today() + timedelta(days=30)).isoformat()
    poll_id = client.post(
        "/api/polls",
        json={"title": "Dos", "weekdays": [5, 6], "max_date": max_date},
    ).json()["id"]
    res = client.get(f"/api/polls/{poll_id}/results").json()
    oids = [o["id"] for o in res["options"]]

    client.post(
        f"/api/polls/{poll_id}/vote", json={"voter": "Ana", "option_ids": [oids[0]]}
    )
    client.post(
        f"/api/polls/{poll_id}/vote", json={"voter": "Beto", "option_ids": [oids[0], oids[2]]}
    )

    res = client.get(f"/api/polls/{poll_id}/results").json()
    assert res["total_voters"] == 2
    assert res["options"][0]["votes"] == 2
    assert res["options"][0]["names"] == ["ana", "beto"]
    assert res["options"][2]["votes"] == 1


def test_option_count_refleja_el_rango(client):
    max_date = (date.today() + timedelta(days=30)).isoformat()
    created = client.post(
        "/api/polls",
        json={"title": "T", "weekdays": [5, 6], "max_date": max_date},
    ).json()
    res = client.get(f"/api/polls/{created['id']}/results").json()
    fechas = [o["date"] for o in res["options"]]
    assert len(fechas) == created["option_count"]
    assert all(f >= date.today().isoformat() for f in fechas)
    assert all(f <= max_date for f in fechas)
