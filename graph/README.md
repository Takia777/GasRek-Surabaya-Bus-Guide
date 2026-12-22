
# Graph

Owner: Naura. Task sheet: [`docs/tasks/naura.md`](../docs/tasks/naura.md).

Neo4j holds the bus network: stops as nodes, consecutive stops on a route as `NEXT` relationships, and walking links between stops of one group as `TRANSFER` relationships. It finds candidate paths, distances and the nearest stops.

## Files

| File | Content |
| --- | --- |
| `import/import_graph.py` | Loads `data/processed/` and `ontology/inferred/` into Neo4j |
| `queries/candidate_paths_direct.cypher` | Paths with no transfer |
| `queries/candidate_paths_1_transfer.cypher` | Paths with one transfer |
| `queries/candidate_paths_2_transfers.cypher` | Paths with two transfers (the maximum) |
| `queries/nearest_stops.cypher` | Nearest stops within a radius (rule R8, 1 km) |
| `queries/search_stops.cypher` | Stop name search on names and aliases |
| `queries/checks.cypher` | Manual validation queries for Neo4j |

The backend reads every `queries/*.cypher` file by name, so a query is changed in its file, never in Python.

## Import (Windows)

1. Open Neo4j Desktop and start the local GasRek instance.
2. Configure the Neo4j credentials in `.env`. Copy `.env.example` to `.env` if necessary.
3. Activate the Python virtual environment:

   ```bash
   .venv\Scripts\activate
   ```

4. Install dependencies if they are not installed:

   ```bash
   python -m pip install -r backend/requirements.txt
   ```

5. Ensure `.env` contains the correct Neo4j connection settings and `GRAPH_BACKEND=neo4j`.
6. Run the importer:

   ```bash
   python graph/import/import_graph.py --reset
   ```

7. Check the printed counts and validate the database using `queries/checks.cypher`.

**Expected dataset:**

| Component | Expected |
| --- | ---: |
| Total Stops | 883 |
| Regular Stops | 725 |
| TransferStop label | 158 |
| Routes | 16 |
| Operators | 3 |
| SERVES | 1,201 |
| NEXT | 1,169 |
| TRANSFER | 394 |
| Unique StopGroups | 514 |

`TransferStop` is an additional label on `Stop` nodes, not a separate set of stop nodes. Therefore, 725 regular Stops plus 158 TransferStop-labelled Stops represent 883 Stops in total.

The `--reset` option deletes existing nodes and relationships in the target database before importing. Verify the database URI and target instance before running it.

## Model

| Element | Properties |
| --- | --- |
| `(:Stop)` | `stop_id`, `name`, `aliases`, `location` (point), `group_id`, `area`, `routes` |
| `(:Stop:TransferStop)` | Extra label on stops inferred as transfer stops by the ontology |
| `(:Route)` | `route_id`, `operator`, `name`, `first_departure`, `last_departure`, `headway_min`, `trip_duration_min` |
| `(:Operator)` | `operator_id`, `name` |
| `(:Route)-[:SERVES]->(:Stop)` | `direction`, `seq`, `cum_km`, `cum_min` |
| `(:Stop)-[:NEXT]->(:Stop)` | `route_id`, `direction`, `seq`, `distance_km`, `travel_min` |
| `(:Stop)-[:TRANSFER]-(:Stop)` | `walk_min`, `distance_m`; one relationship per pair, matched in both directions |
| `(:Route)-[:OPERATED_BY]->(:Operator)` | — |

## Where the ontology comes in

StopGroup mappings and the `TransferStop` label come from Nashwa's ontology exports:

| File | Content |
| --- | --- |
| `ontology/inferred/stop_groups.csv` | Stop-to-StopGroup mappings |
| `ontology/inferred/transfer_stops.csv` | Stops classified as `TransferStop` by HermiT |

The latest exports contain 883 StopGroup mappings, 514 unique StopGroups and 158 inferred TransferStops.

StopGroup membership is stored in the `group_id` property of each Stop node. Multi-route StopGroup candidates are identified through Python aggregation during the export process; they are not a separate OWL class inferred by HermiT.

The importer uses the ontology exports when available and can fall back to `data/processed/stop_groups.csv`. The active source is reported through `transfer_source` in `GET /health`.

## How a search uses the graph

1. The three candidate-path queries return route sequences: which bus, where to board, where to get off, and walking minutes. The search may start or end at any stop of the origin's or destination's group.
2. Path constraints prevent repeating the same route in the same direction, avoid doubling back, and limit the number of transfers.
3. Paths are ranked by a score based on travel time, walking time and transfer penalties. The score orders candidates; actual clock times are calculated by the backend using the timetable data.

## Assumptions

- Travel time between stops comes from the Moovit timetable (`route_stops.travel_min_from_prev`, see `data/README.md`).
- Walking speed is 4.8 km/h (80 m per minute), with at least 1 minute between two stops in one group. Stop groups are at most 250 m wide.
- Changing buses needs at least 1 minute on top of walking.

## Graph backend

Neo4j is the primary graph database used by GasRek for route searching, path traversal and nearest-stop queries.

The backend supports two graph implementations:

- `Neo4jGraph`: executes Cypher queries against the Neo4j database.
- `MemoryGraph`: provides a Python-based graph implementation for isolated testing and optional fallback execution.

Set `GRAPH_BACKEND=neo4j` in `.env` to use Neo4j as the required graph backend.

Set `GRAPH_BACKEND=memory` only when intentionally running the in-memory implementation, such as during isolated tests.

The active graph backend can be checked through `GET /health`.
