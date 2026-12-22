# Backend

Owner: Naura. Task sheet: [`docs/tasks/naura.md`](../docs/tasks/naura.md).

FastAPI service that runs a search through the graph and the rules, and serves the frontend and the chatbot. Endpoints and data shapes: [`docs/api-contract.md`](../docs/api-contract.md).

## Run (Windows)

From the repository folder:

1. Install Python packages: `pip install -r backend/requirements.txt`.
2. Start the local Neo4j database through Neo4j Desktop.
3. Copy `.env.example` to `.env` and configure the Neo4j credentials.
4. Set `GRAPH_BACKEND=neo4j`.
5. Import the transportation network: `python graph/import/import_graph.py --reset`.
6. Start the API: `uvicorn backend.app.main:app --reload`.
7. Open http://127.0.0.1:8000/docs.

Check `GET /health` to verify that `neo4j` is `true` and `graph_backend` is `neo4j`.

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
