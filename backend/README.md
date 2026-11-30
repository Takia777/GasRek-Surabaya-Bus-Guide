# Backend

Owner: Naura. Task sheet: [`docs/tasks/naura.md`](../docs/tasks/naura.md).

FastAPI service that runs a search through the graph and the rules, and serves the frontend and the chatbot. Endpoints and data shapes: [`docs/api-contract.md`](../docs/api-contract.md).

## Run (Windows)

From the repo folder:

1. `pip install -r backend/requirements.txt` (once)
2. Start Neo4j Desktop and import the graph (see [`graph/README.md`](../graph/README.md)). Without Neo4j the backend still works with its in-memory graph.
3. `uvicorn backend.app.main:app --reload`
4. Open http://127.0.0.1:8000/docs to try every endpoint from the browser.

`GET /health` shows which parts are active: `graph_backend` (`neo4j` or `memory`), `rules_engine` and `transfer_source`.

## Structure

| File | Content |
| --- | --- |
| `app/main.py` | API entry point and endpoints |
| `app/config.py` | Reads settings from `.env` |
| `app/data.py` | Stops, route order, distances and the real timetable from `data/processed/` |
| `app/graph_client.py` | Neo4j queries, plus the in-memory copy of the same search |
| `app/search.py` | One search: graph → timetable → rules → alternative stop |
| `app/rules_client.py` | Picks the rules module: `rules/engine.py`, then `rules/engine_fallback.py`, then the interim copy |
| `app/interim_rules.py` | Temporary rules so the backend works before the rules module is ready (27 Nov) |
| `requirements.txt` | Python dependencies |

## How one search runs

1. Check the request (stops exist, time is `HH:MM`, passenger type and filter are valid).
2. The graph returns candidate paths with up to 2 transfers.
3. Each path gets real bus times from `stop_times.csv` for today's day type (weekday, Saturday, Sunday), for the next 4 buses. Buses that already left are never used.
4. The rules module sets the fare, the status message and the filter.
5. When the status is `ended_today` or `no_route`, the backend looks for the nearest stop within 1 km (near the destination first, then near the origin) from which a bus is still available, and returns it as `alternative_stop`.

## Settings (`.env`)

| Name | Default | Meaning |
| --- | --- | --- |
| `GRAPH_BACKEND` | `auto` | `auto` uses Neo4j when it answers, otherwise memory; `neo4j` or `memory` to force one |
| `RULES_ENGINE` | `prolog` | `prolog`, `python` (engine_fallback) or `interim` |
| `ALTERNATIVE_RADIUS_M` | `1000` | Radius for the alternative stop |
| `MAX_TRANSFERS` | `2` | Maximum transfers per trip |

## Tests

`python -m pytest tests -q` runs the graph, API and chatbot tests on the real dataset, without Neo4j and without a Gemini key.

`POST /chat` hands the message to the chatbot (see [`chatbot/README.md`](../chatbot/README.md)).
