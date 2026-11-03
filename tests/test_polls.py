def test_crear_encuesta(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "Quedada del sábado",
            "weekdays": [5, 6],
            "max_date": "2026-12-15",
        },
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert len(data["id"]) == 10
    assert data["url"].endswith(f"/p/{data['id']}")
    assert data["option_count"] > 0


def test_id_unico(client):
    ids = {
        client.post(
            "/api/polls", json={"title": "t", "weekdays": [5], "max_date": "2026-12-15"}
        ).json()["id"]
        for _ in range(20)
    }
    assert len(ids) == 20


def test_titulo_obligatorio(client):
    r = client.post(
        "/api/polls", json={"title": "  ", "weekdays": [5], "max_date": "2026-12-15"}
    )
    assert r.status_code == 422


def test_sin_dias_seleccionados(client):
    r = client.post(
        "/api/polls", json={"title": "t", "weekdays": [], "max_date": "2026-12-15"}
    )
    assert r.status_code == 422


def test_max_date_no_pasado(client):
    r = client.post(
        "/api/polls", json={"title": "t", "weekdays": [5], "max_date": "2020-01-01"}
    )
    assert r.status_code == 422


def test_max_date_muy_lejano(client):
    r = client.post(
        "/api/polls", json={"title": "t", "weekdays": [5], "max_date": "2099-01-01"}
    )
    assert r.status_code == 422


def test_weekday_invalido(client):
    r = client.post(
        "/api/polls", json={"title": "t", "weekdays": [9], "max_date": "2026-12-15"}
    )
    assert r.status_code == 422
