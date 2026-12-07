# Rules

Owner: Fathiya. Task sheet: [`docs/tasks/fathiya.md`](../docs/tasks/fathiya.md).

Rules decide what the user sees: departure and arrival times, fares, which routes are still available, the fastest or cheapest route, and the "routes ended" or "no route" messages with an alternative stop.

## Files

| File | Content |
| --- | --- |
| `gasrek.pl` | Rules in SWI-Prolog |
| `engine.py` | Python bridge (PySwip) used by the backend |
| `engine_fallback.py` | Same rules in Python, used only if PySwip cannot run |

## Requirements and engine selection

- Python 3.11 or newer (`pip install -r backend/requirements.txt`).
- For the Prolog engine: SWI-Prolog 9 and PySwip. Without them the backend switches to `engine_fallback.py` automatically.

The backend chooses the engine from `RULES_ENGINE` in `.env`:

| Value | Engine |
| --- | --- |
| `prolog` (default) | `engine.py` (Prolog through PySwip); falls back to `engine_fallback.py` if PySwip or SWI-Prolog cannot run |
| `python` | `engine_fallback.py` only |
| `interim` | The backend's own temporary rules (`backend/app/interim_rules.py`), not this module |

`GET /health` shows the active engine in `rules_engine`.

## Rule list

| Code | Rule |
| --- | --- |
| R1 | Fare per trip by operator and passenger type |
| R2 | Free transfer within the operator's transfer window |
| R3 | Free passengers pay nothing |
| R4 | Departure time at a stop = first departure + n × headway + travel time to that stop |
| R5 | Hide buses that have already left |
| R6 | Routes exist but none left today → "Sisa rute hari ini sudah habis, tunggu besok" |
| R7 | No route at all → "Tidak ada rute untuk tujuan tersebut" |
| R8 | For R6 and R7, suggest the nearest stop with a route within 1 km, otherwise "tidak ada". Runs in the backend (graph query), not in `evaluate` |
| R9 | Fastest filter → one route with the shortest duration, counted from the search time to arrival (waiting included) |
| R10 | Cheapest filter → one route with the lowest fare; ties go to the faster route |
| R11 | Equal duration → fewer transfers first |
| R12 | Waiting time at a transfer stop comes from the next bus's schedule |

## Fare values

Source: [`data/raw/fares.md`](../data/raw/fares.md), retrieved 21 November 2026. The same values are in `gasrek.pl` (`fare_by_type`).

| Passenger type | Fare per ticket |
| --- | --- |
| `general` | Rp5.000 |
| `student` | Rp2.500 (student card or school uniform) |
| `elderly` (60+), `child` (under 5), `disabled`, `veteran` | Rp0 |

One ticket is valid for 2 hours (`ticket_validity_min(120)`). A transfer within 2 hours of the first boarding needs no new payment (R2); a leg boarded after that costs another ticket. Promotional fares are not modelled.

## Python interface

`engine.py` exposes one function, called by the backend after the graph returns candidate paths:

```python
from engine import evaluate

result = evaluate(candidates, search_time, passenger_type, filter_name="all")
```

### Input

| Argument | Type | Description |
| --- | --- | --- |
| `candidates` | list | Candidate paths from the graph, in order of travel time. Each is `{"legs": [leg, ...]}` |
| `search_time` | str | `"HH:MM"`, 24-hour |
| `passenger_type` | str | `general`, `student`, `elderly`, `child`, `disabled`, `veteran` |
| `filter_name` | str | `all`, `fastest`, `cheapest`. Any other value raises `ValueError` |

Each `leg`:

| Field | Description |
| --- | --- |
| `route_id`, `operator`, `direction` | Route and direction as shown to the user |
| `first_departure`, `last_departure` | `"HH:MM"`, first and last departure of the route from its first stop |
| `headway_min` | Minutes between buses |
| `board_stop`, `alight_stop` | `{"stop_id": ..., "name": ...}` |
| `board_offset_min`, `alight_offset_min` | Minutes of travel from the route's first stop to the boarding and alighting stops |
| `walk_min_from_previous` | Walking minutes from the previous leg's alighting stop (0 for the first leg) |
| `distance_km` | Distance of this leg |
| `stops` | Ordered stops passed, each `{"stop_id", "name", "lat", "lon"}` |

### Output

```python
{"status": "ok" | "ended_today" | "no_route",
 "message": str | None,
 "routes": [ ... ]}   # same route objects as POST /routes/search
```

Example (`student`, filter `all`, one leg of route R2 boarding at 15:00, with the stop list shortened):

```python
{"status": "ok",
 "message": None,
 "routes": [{
     "departure_time": "15:00", "arrival_time": "15:17",
     "duration_min": 17, "transfers": 0, "fare": 2500, "distance_km": 5.0,
     "legs": [{"route_id": "R2", "board_stop": {...}, "alight_stop": {...},
               "departure_time": "15:00", "arrival_time": "15:17",
               "stops": [...], "distance_km": 5.0}]}]}
```

`alternative_stop` is not returned here. The backend adds it when `status` is `ended_today` or `no_route`.

### Notes

- Departure times are computed from first departure, headway and travel offset (R4), not read from per-trip timetables.
- One route is returned per candidate path, using the earliest bus not yet departed.
- Fare uses the boarding time of every leg: legs boarded within 2 hours of the first boarding share one ticket (R2).

## Tests

One test per rule R1–R12 is in `tests/rules/` (`test_rules_fare.py`, `test_rules_time.py`, `test_rules_messages.py`, `test_rules_filter.py`, `test_engine.py`). `tests/rules_python/` tests `engine_fallback.py`. From the repository root:

```bash
python -m pytest tests -q
```

The tests need neither Neo4j nor a Gemini key.

The automated tests run with `RULES_ENGINE=python` (set in `tests/conftest.py`), so they check `engine_fallback.py`. To check the Prolog engine, start the backend and see `rules_engine` in `GET /health`.
