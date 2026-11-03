from tests.helpers import voters, votes_by_option


def test_votar_requiere_nombre(client, poll):
    r = client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "  ", "option_ids": []}
    )
    assert r.status_code == 422


def test_votar_multiples_opciones(client, db, poll, options):
    r = client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[0], options[1]]},
    )
    assert r.status_code == 200
    vbo = votes_by_option(db, poll["id"])
    assert vbo[options[0]] == ["ana"]
    assert vbo[options[1]] == ["ana"]
    assert voters(db, poll["id"]) == {"ana"}


def test_editar_elimina_votos_no_marcados(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote",
        json={"voter": "Ana", "option_ids": [options[0], options[1]]},
    )
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    vbo = votes_by_option(db, poll["id"])
    assert vbo.get(options[1], []) == []
    assert vbo[options[0]] == ["ana"]
    assert voters(db, poll["id"]) == {"ana"}


def test_nombre_case_insensitive(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "ana", "option_ids": [options[0]]}
    )
    vbo = votes_by_option(db, poll["id"])
    assert vbo[options[0]] == ["ana"]
    assert voters(db, poll["id"]) == {"ana"}


def test_option_id_de_otra_encuesta_rechazado(client, poll, options):
    otro = client.post(
        "/api/polls", json={"title": "otro", "weekdays": [5], "max_date": "2026-12-15"}
    ).json()
    r = client.post(
        f"/api/polls/{otro['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    assert r.status_code == 422


def test_borrar_votos(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    r = client.post(f"/api/polls/{poll['id']}/delete-vote", json={"voter": "Ana"})
    assert r.status_code == 200
    assert votes_by_option(db, poll["id"]).get(options[0], []) == []
    assert voters(db, poll["id"]) == set()


def test_votar_en_encuesta_inexistente(client):
    r = client.post("/api/polls/xxxxxxx/vote", json={"voter": "Ana", "option_ids": []})
    assert r.status_code == 404


def test_dos_votantes_distintos(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Beto", "option_ids": [options[0]]}
    )
    vbo = votes_by_option(db, poll["id"])
    assert sorted(vbo[options[0]]) == ["ana", "beto"]
    assert voters(db, poll["id"]) == {"ana", "beto"}


def test_voto_con_lista_vacia_quita_el_voto(client, db, poll, options):
    client.post(
        f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": [options[0]]}
    )
    client.post(f"/api/polls/{poll['id']}/vote", json={"voter": "Ana", "option_ids": []})
    assert votes_by_option(db, poll["id"]).get(options[0], []) == []
    assert voters(db, poll["id"]) == set()
