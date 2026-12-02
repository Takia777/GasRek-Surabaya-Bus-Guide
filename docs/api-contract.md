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

With `filter` = `fastest` or `cheapest`, `routes` contains exactly one item. `fastest` = the shortest time from the chosen departure time to arrival, waiting included (ties: fewer transfers). `cheapest` = the lowest fare (ties: the faster route, then fewer transfers). Rules R9–R11 in `rules/README.md`.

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

Called by the backend after the graph returns candidate paths. Interface, input and output: [`rules/README.md`](../rules/README.md) ("Python interface"), function `evaluate(candidates, search_time, passenger_type, filter_name)`.

- The rules compute the bus times (R4, R5, R12 from first and last departure and headway), fares (R1–R3), status and message (R6, R7) and the filter (R9–R11).
- `backend/app/search.py` (`rules_candidates`) turns the graph's candidate paths into the rules' input: first/last departure and headway for today's day type from `data/processed/schedules.csv`, minutes from the first stop (`board_offset_min`, `alight_offset_min`), walking minutes, distance and stops.
- The backend picks `rules/engine.py` (Prolog through PySwip); if SWI-Prolog cannot run it uses `rules/engine_fallback.py`, the same rules written in Python. `GET /health` shows which one is active in `rules_engine`.
- R8 (alternative stop) runs in the backend with the graph's nearest-stop query, within 1 km.
- With `filter` = `all`, the backend removes repeated routes and routes that leave no later and arrive no earlier than another, keeps the earliest 8, and sorts them by departure.
