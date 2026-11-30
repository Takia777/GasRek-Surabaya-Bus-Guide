# API contract

This document fixes the requests and responses between components so the team can work in parallel. The frontend can use these shapes as mock data before the backend is ready. This contract is final. If a change is truly needed, report it to Naura first; the file is updated before any code changes.

Conventions: times are `HH:MM` (24-hour, Asia/Jakarta), distances in kilometers, durations in minutes, fares in rupiah (integer).

## Backend API

### `GET /health`

```json
{ "status": "ok", "neo4j": true, "rules": true, "llm": false,
  "graph_backend": "neo4j", "rules_engine": "interim", "chatbot_mode": "fallback",
  "transfer_source": "data/processed/stop_groups.csv" }
```

### `GET /stops?q=its&limit=10`

```json
[
  { "stop_id": "STP0001", "name": "Halte ITS", "group_id": "GRP0001", "operators": ["Suroboyo Bus", "Wira Wiri"], "lat": -7.28, "lon": 112.79 }
]
```

### `POST /routes/search`

Request:

```json
{
  "origin_stop_id": "STP0001",
  "destination_stop_id": "STP0200",
  "departure_time": "15:00",
  "passenger_type": "student",
  "filter": "all"
}
```

- `passenger_type`: `general` (Rp5.000) | `student` (Rp2.500) | `elderly`, `child`, `disabled`, `veteran` (free); values from `data/processed/fares.csv`
- `filter`: `all` | `fastest` | `cheapest`

Response:

```json
{
  "status": "ok",
  "message": null,
  "routes": [
    {
      "departure_time": "15:06",
      "arrival_time": "16:02",
      "duration_min": 56,
      "transfers": 1,
      "fare": 2500,
      "distance_km": 14.2,
      "legs": [
        {
          "route_id": "FD11",
          "operator": "Wira Wiri",
          "direction": "Shelter Bulak → Terminal Bratang",
          "board_stop": { "stop_id": "STP0001", "name": "Halte ITS" },
          "alight_stop": { "stop_id": "STP0050", "name": "Terminal Bratang" },
          "departure_time": "15:06",
          "arrival_time": "15:31",
          "stops": [ { "stop_id": "STP0001", "name": "Halte ITS", "lat": -7.28, "lon": 112.79 } ],
          "distance_km": 7.1
        }
      ]
    }
  ],
  "alternative_stop": null
}
```

Extra fields that the frontend may use: `walk_after_min` on each route (walk from the last bus to the destination), `walk_before_min` on each leg, `distance_m` and `replaces` (`destination` or `origin`) on `alternative_stop`.

`status` values and their messages:

| `status` | `message` | `routes` | `alternative_stop` |
| --- | --- | --- | --- |
| `ok` | `null` | one or more | `null` |
| `ended_today` | "Sisa rute hari ini sudah habis, tunggu besok" | empty | a stop object, or `null` with text "tidak ada" shown by the UI |
| `no_route` | "Tidak ada rute untuk tujuan tersebut" | empty | a stop object, or `null` |
| `error` | description of the error | empty | `null` |

With `filter` = `fastest` or `cheapest`, `routes` contains exactly one item. `fastest` = the route that arrives first (ties: shorter trip, then fewer transfers). `cheapest` = the lowest fare (ties: arrives first).

### `POST /chat`

Request:

```json
{ "session_id": "abc123", "message": "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar" }
```

Response:

```json
{
  "reply": "Ada 3 rute yang masih tersedia. Yang tercepat: naik FD11 dari Halte ITS pukul 15.06 ...",
  "search": { "origin_stop_id": "STP0001", "destination_stop_id": "STP0200", "departure_time": "15:00", "passenger_type": "student", "filter": "all" },
  "result": { "status": "ok", "routes": [], "alternative_stop": null },
  "needs_clarification": false,
  "options": [],
  "mode": "gemini"
}
```

- `search` and `result` are `null` when the chatbot only asks something back (missing or ambiguous stop).
- `options` items: `{ "stop_id", "name", "area", "routes" }`. The UI may show them as buttons; sending the number ("1") or the stop name as the next message picks one.
- `mode` is `gemini` or `fallback`.

When a stop name is ambiguous, `needs_clarification` is `true` and `options` lists candidate stops for the user to pick.

## Rules module

Called by the backend after the graph returns candidate paths and the backend has put real bus times on them from the timetable (rules R4 and R12 are therefore already applied to these times; the rules module may still keep its own R4 for routes without a timetable).

The module exposes one function, in `rules/engine.py` (Prolog through PySwip) or `rules/engine_fallback.py` (Python):

```python
def evaluate(payload: dict) -> dict: ...
```

Input `payload`:

```json
{
  "departure_time": "07:00",
  "passenger_type": "student",
  "filter": "all",
  "has_candidate_paths": true,
  "options": [
    {
      "id": 0,
      "legs": [
        { "route_id": "R2", "operator_id": "TSS", "departure_time": "07:16", "arrival_time": "07:25", "walk_before_min": 0 },
        { "route_id": "FD7", "operator_id": "WW", "departure_time": "07:31", "arrival_time": "07:45", "walk_before_min": 2 }
      ]
    }
  ],
  "fares": [ { "operator_id": "SB", "passenger_type": "student", "amount": "2500", "transfer_window_min": "120" } ]
}
```

- `has_candidate_paths` is `true` when the graph found a path, even if no bus is left today (used for R6 versus R7).
- `fares` holds the rows of `data/processed/fares.csv` as text.

Output:

```json
{
  "status": "ok",
  "message": null,
  "routes": [
    { "id": 0, "departure_time": "07:16", "arrival_time": "07:45", "duration_min": 29, "transfers": 1, "fare": 2500 }
  ]
}
```

- `id` points back to the option in the input; the backend fills in stops, distances and names.
- `status` and `message` follow the table under `POST /routes/search`. With `filter` = `fastest` or `cheapest`, `routes` has exactly one item.
- The backend adds `alternative_stop` when the status is `ended_today` or `no_route`.

`backend/app/interim_rules.py` follows this same interface and can be used as a reference. It is removed once the rules module is merged.
