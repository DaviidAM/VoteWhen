# Quedadas

App web sencilla para organizar **qué día quedamos** con amigos.

1. Creas una encuesta: título + días de la semana + fecha máxima.
2. El sistema genera **una opción por cada fecha** que coincide con los días elegidos dentro del rango.
3. Obtienes un **ID único** y un link compartible `/p/{id}`.
4. Quien entra escribe su **nombre** y marca las opciones que prefiera (multi-select).
5. Se ven los **resultados** por opción (votos + nombres) y se pueden **editar** o **quitar** el voto.

Sin cuentas, sin login, sin build step de frontend.

## Stack

Python 3.11 · FastAPI · SQLAlchemy 2.x · Jinja2 · JS vanilla · SQLite · uv · Docker

Tema oscuro único (paleta Electric Indigo + Cyan):
bg `#0A0A0F` · surface `#16161F` · primary `#6366F1` · accent `#22D3EE` ·
text `#E5E7EB` · muted `#9CA3AF` · border `#312E5B`

## Arrancar en local (uv)

```bash
uv sync
uv run uvicorn main:app --host 0.0.0.0 --port 8520
# http://127.0.0.1:8520
```

Tests y lint:

```bash
uv run pytest -q
uv run ruff check .
```

## Arrancar con Docker

```bash
docker compose up -d
curl -s http://127.0.0.1:8520/api/health   # {"ok":true}
docker compose down
```

## Cómo crear una encuesta

- Abre `http://127.0.0.1:8520/`.
- Escribe el título, marca los días (L–V vienen precargados) y elige la fecha máxima
  (o usa los presets de 1 / 3 / 6 meses).
- Al crear, aparece el link para compartir (botón «Copiar link»).

Cada encuesta genera una opción por fecha que coincida: p. ej. días `[sábado, domingo]`
con horizonte de 1 mes desde 2026-11-01 da 9 opciones.

## Cómo votar

- Abre el link `/p/{id}`.
- Escribe tu nombre (se guarda en `localStorage` bajo `quedadas_voter_<id>`).
  **Tu nombre es tu identidad**: `Ana` y `ana` son la misma persona.
- Marca las opciones que te valen (puedes marcar varias) y pulsa «Enviar mi voto».
- «Cambiar mis respuestas» vuelve a dejar en blanco las marcas para re-votar;
  «Quitar mi voto» elimina todos tus votos.

## API

| Método | Ruta | Body | Respuesta |
|---|---|---|---|
| GET | `/` | — | HTML: formulario de creación |
| GET | `/api/health` | — | `{"ok":true}` |
| POST | `/api/polls` | `{title, weekdays:[0..6], max_date:"YYYY-MM-DD"}` | `201 {id, url, option_count}` |
| GET | `/p/{id}` | — | HTML: página de la encuesta |
| POST | `/api/polls/{id}/vote` | `{voter, option_ids:[int]}` | `200 {ok:true}` |
| POST | `/api/polls/{id}/delete-vote` | `{voter}` | `200 {ok:true}` |
| GET | `/api/polls/{id}/results` | — | `200 {poll, options:[{id,date,label,votes,names}], total_voters}` |

`weekdays` usa `0=lunes … 6=domingo`. `max_date` es **inclusivo** y el horizonte
máximo es de 365 días.

## Dónde está la base de datos

SQLite en `~/.data/quedadas/quedadas.db` (en Docker, en el volumen `quedadas_data`).
Se puede forzar otra ruta con `QUEDADAS_DATA_DIR` o otra URL con `QUEDADAS_DB_URL`.

## Limitación del timezone

Todas las fechas se calculan con la **fecha local del servidor**. Un usuario en
otro huso horario puede ver un día desplazado respecto a su calendario local.

## Criterios de aceptación

| AC | Descripción | Verificación |
|---|---|---|
| AC-1 | `POST /api/polls` → 201 con `id` (10 chars), `url` y `option_count` > 0 | `tests/test_polls.py::test_crear_encuesta` |
| AC-2 | días [5,6] en 2026-11 → exactamente 9 opciones | `tests/test_dates.py::test_sabados_y_domingos_en_un_mes` |
| AC-3 | días [0..4] en 2026-11 → 21 opciones, ninguna fin de semana | `tests/test_dates.py::test_solo_lunes_a_viernes` |
| AC-4 | `max_date` inclusivo | `tests/test_dates.py::test_max_date_inclusivo` |
| AC-5 | validaciones → 422 (título, weekdays, pasado, >365 días) | `tests/test_polls.py` (5 tests) |
| AC-6 | 20 creaciones → 20 ids distintos | `tests/test_polls.py::test_id_unico` |
| AC-7 | voto sin nombre → 422 | `tests/test_votes.py::test_votar_requiere_nombre` |
| AC-8 | multi-select: varias opciones por votante | `tests/test_votes.py::test_votar_multiples_opciones` |
| AC-9 | re-votar (case-insensitive) edita los votos | `tests/test_votes.py::test_editar_elimina_votos_no_marcados`, `::test_nombre_case_insensitive` |
| AC-10 | `option_id` de otra encuesta → 422 | `tests/test_votes.py::test_option_id_de_otra_encuesta_rechazado` |
| AC-11 | `delete-vote` deja la opción a 0 y `total_voters` a 0 | `tests/test_votes.py::test_borrar_votos` |
| AC-12 | `/results` con la forma `{poll, options:[...], total_voters}` | `tests/test_results.py` |
| AC-13 | `GET /` con input título + 7 checkboxes `name="weekdays"` | `tests/test_frontend_contract.py::test_index_tiene_formulario` |
| AC-14 | `GET /p/{id}` con título de la encuesta e input de nombre | `tests/test_frontend_contract.py::test_poll_page_muestra_titulo` |
| AC-15 | sin nombre en `localStorage` no se muestran las opciones | `tests/test_frontend_contract.py::test_poll_page_oculta_opciones_hasta_tener_nombre` + `scripts/visual_check.py` |
| AC-16 | UI permite re-votar y quitar el voto; resultados sin recargar | `static/app.js` + `scripts/visual_check.py` |
| AC-17 | `docker compose up -d` + `/api/health` → `{"ok":true}` | gate manual (abajo) |
| AC-18 | screenshots en `docs/screenshots/` (375x812 y 1280x800) | `scripts/visual_check.py` |

## Verificación

```bash
uv run pytest -q
uv run ruff check .
docker compose up -d
curl -s http://127.0.0.1:8520/api/health
curl -s -X POST http://127.0.0.1:8520/api/polls -H 'Content-Type: application/json' \
  -d '{"title":"Test","weekdays":[5,6],"max_date":"2026-12-20"}'
```

## Puerto

`8520` (host y contenedor). Fila para el registro de puertos:

```
| Quedadas | 8520 | 8520 | 0.0.0.0 | Docker, compose |
```
