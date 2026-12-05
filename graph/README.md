# Graph

Owner: Naura. Task sheet: [`docs/tasks/naura.md`](../docs/tasks/naura.md).

Neo4j holds the bus network: stops as nodes, consecutive stops on a route as `NEXT` relationships, and walking links between stops of one group as `TRANSFER` relationships. It finds candidate paths, distances and the nearest stops.

## Files

| File | Content |
| --- | --- |
| `import/import_graph.py` | Loads `data/processed/` (and `ontology/inferred/` when present) into Neo4j, from an empty database |
| `queries/candidate_paths_direct.cypher` | Paths with no transfer |
| `queries/candidate_paths_1_transfer.cypher` | Paths with one transfer |
| `queries/candidate_paths_2_transfers.cypher` | Paths with two transfers (the maximum) |
| `queries/nearest_stops.cypher` | Nearest stops within a radius (rule R8, 1 km) |
| `queries/search_stops.cypher` | Stop name search on names and aliases |
| `queries/checks.cypher` | Manual checks to paste into Neo4j Browser after the import |

The backend reads every `queries/*.cypher` file by name, so a query is changed in its file, never in Python.

## Import (Windows)

1. Open Neo4j Desktop 5, create a local database (name `gasrek`, any password) and start it.
2. Put the password in `.env` (`NEO4J_PASSWORD=...`). Copy `.env.example` to `.env` first if it does not exist.
3. In the repo folder, open a terminal and run once: `pip install -r backend/requirements.txt`
4. Run: `python graph/import/import_graph.py --reset`
5. The script prints the counts. Expected: 832 `Stop`, 16 `Route`, 3 `Operator`, 1,201 `SERVES`, 1,169 `NEXT`.
6. Open Neo4j Browser and run the queries in `queries/checks.cypher` to see the network.

`--reset` empties the database first, so the import can be repeated at any time.

## Model

| Element | Properties |
| --- | --- |
| `(:Stop)` | `stop_id`, `name`, `aliases`, `location` (point), `group_id`, `area`, `routes` |
| `(:TransferStop)` | Extra label on stops the ontology infers as transfer stops |
| `(:Route)` | `route_id`, `operator`, `name`, `first_departure`, `last_departure`, `headway_min`, `trip_duration_min` |
| `(:Operator)` | `operator_id`, `name` |
| `(:Route)-[:SERVES]->(:Stop)` | `direction`, `seq`, `cum_km`, `cum_min` (distance and minutes from the first stop of that direction) |
| `(:Stop)-[:NEXT]->(:Stop)` | `route_id`, `direction`, `seq`, `distance_km`, `travel_min` |
| `(:Stop)-[:TRANSFER]-(:Stop)` | `walk_min`, `distance_m`; one relationship per pair, matched in both directions |
| `(:Route)-[:OPERATED_BY]->(:Operator)` | — |

## Where the ontology comes in

Stop groups (`TRANSFER`) and the `TransferStop` label come from Nashwa's export:

| File | Columns |
| --- | --- |
| `ontology/inferred/stop_groups.csv` | `group_id`, `stop_id` (one row per stop) |
| `ontology/inferred/transfer_stops.csv` | `stop_id` (stops the reasoner classifies as `TransferStop`) |

Until those files exist, the import uses `data/processed/stop_groups.csv`, and the script and `GET /health` say which source is active (`transfer_source`).

## How a search uses the graph

1. The three candidate-path queries return route sequences: which bus, where to board, where to get off, and walking minutes. The search may start or end at any stop of the origin's or destination's group.
2. Rules for sensible paths: never the same route in the same direction twice (the same route in the other direction is allowed, which matters for one-way loops), a later bus never stops at a place an earlier bus already went through (no doubling back), the 2 best transfer points per route combination are kept.
3. Paths are ranked by a score (minutes on board and on foot + 10 per transfer). The score only orders candidates; real clock times come from the timetable in the backend.

## Assumptions

- Travel time between stops comes from the Moovit timetable (`route_stops.travel_min_from_prev`, see `data/README.md`).
- Walking speed 4.8 km/h (80 m per minute), at least 1 minute between two stops of one group. Stop groups are at most 250 m wide.
- Changing buses needs at least 1 minute on top of walking.

## In-memory copy

`backend/app/graph_client.py` contains `MemoryGraph`, the same search logic in Python on the CSV files. The backend uses it automatically when Neo4j is not running (and the tests use it), so a demo does not stop if the database is off. Set `GRAPH_BACKEND=neo4j` in `.env` to require Neo4j.
