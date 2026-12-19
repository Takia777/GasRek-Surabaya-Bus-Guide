# Data

This directory contains route, stop, timetable, and fare datasets for the three public transportation operators in Surabaya: **Suroboyo Bus**, **Wira Wiri Suroboyo**, and **Trans Semanggi Suroboyo**. The dataset snapshot is dated **21 November 2026**.

## 1. Dataset Overview

| Item | Count |
|---|---:|
| Operators | 3 |
| Routes | 16 |
| Route directions | 32 |
| Individual stops | 883 |
| Legacy Stop IDs preserved | 832 |
| Newly separated Stop IDs | 51 |
| Stop visits in `route_stops.csv` | 1,201 |
| StopGroups | 514 |
| Multi-route StopGroup candidates | 115 |
| Scheduled trips | 1,870 |
| Stop-time records | 72,756 |
| Kecamatan covered | 29 of 31 in Surabaya, plus Terminal Purabaya in Waru, Sidoarjo |

### Routes by Operator

| Operator | Routes |
|---|---|
| Suroboyo Bus | R1, R4, R5, SBT |
| Wira Wiri Suroboyo | FD2, FD3, FD4, FD5, FD6, FD7, FD8, FD9, FD10, FD11, FD12 |
| Trans Semanggi Suroboyo | R2 (also known as K2L) |

## 2. Stop Identity and StopGroup

The dataset distinguishes between an individual stop and a geographical stop group.

- **Stop ID (`stop_id`)** identifies one individual bus stop.
- **StopGroup ID (`group_id`)** identifies a geographical group of nearby stops that can be considered a potential walking-transfer location.

Stops with different identities, such as opposite sides of a road (A/B), retain separate Stop IDs even when they belong to the same StopGroup.

The dataset revision separated 51 previously merged stop identities while preserving all 832 legacy Stop IDs and their original identities.

| Component | Previous | Current |
|---|---:|---:|
| Individual Stops | 832 | 883 |
| StopGroups | 514 | 514 |
| Newly separated Stops | 0 | 51 |

The original Moovit identifiers are retained in the `moovit_stop_ids` field. The mapping between original Moovit IDs and legacy Stop IDs is documented in `raw/legacy_stop_id_map.csv`.

This mapping helps preserve existing references when the stop dataset is regenerated.

### StopGroup Rules

Nearby stops may belong to the same StopGroup when they satisfy the geographical grouping criteria implemented in `scripts/build_db.py`.

A StopGroup can contain multiple individual stops. Its membership is recorded in `processed/stop_groups.csv`.

A group served by multiple routes is a candidate for walking transfer. The current dataset contains 115 multi-route StopGroup candidates.

## 3. Data Sources

| Data | Source |
|---|---|
| Routes, directions, stop order, stop coordinates, and timetables | Moovit, Surabaya (metro 4524) |
| Kecamatan of each stop | OpenStreetMap administrative boundaries (administrative level 6) |
| Fare information | Sources listed in `raw/fares.md` |
| Route status and exclusions | Sources documented in `processed/excluded_routes.csv` |

## 4. Directory Structure

| Directory/File | Description |
|---|---|
| `raw/moovit/` | Original Moovit route, stop, coordinate, timetable, and duration data |
| `raw/fares.md` | Fare information and references |
| `raw/legacy_stop_id_map.csv` | Mapping of 886 raw Moovit IDs to 832 legacy Stop IDs and StopGroups |
| `scripts/build_db.py` | Builds the processed route, stop, and StopGroup datasets |
| `scripts/build_times.py` | Builds trip and stop-time datasets |
| `processed/` | Clean datasets used by the ontology and graph components |

## 5. Processed Files

### `operators.csv`

| Column | Description |
|---|---|
| `operator_id` | Operator code: `SB`, `WW`, or `TSS` |
| `name` | Operator name |

### `routes.csv`

One row per route.

| Column | Description |
|---|---|
| `route_id` | Route identifier |
| `operator_id` | Operator reference |
| `name` | Route name |
| `first_departure`, `last_departure` | Earliest and latest departure |
| `headway_min` | Average headway in minutes |
| `trip_duration_min` | Average one-way trip duration |
| `source`, `retrieved_on`, `source_url` | Data source and retrieval date |
| `notes` | Additional route information |

### `schedules.csv`

One row per route, direction, and day type.

| Column | Description |
|---|---|
| `route_id` | Route identifier |
| `direction` | `outbound` or `inbound` |
| `headsign` | Direction destination |
| `day_type` | `weekday`, `saturday`, or `sunday` |
| `first_departure`, `last_departure` | Departure time range |
| `headway_min` | Average interval between buses |
| `trip_duration_min` | Scheduled journey duration |
| `distance_km` | Estimated route distance |
| `stop_count` | Number of stops |
| `trip_count` | Number of scheduled trips |

### `trips.csv`

One row per scheduled trip.

| Column | Description |
|---|---|
| `trip_id` | Unique trip identifier |
| `route_id`, `direction` | Route and direction |
| `service` | Operating day category |
| `departure_time`, `arrival_time` | First-stop and last-stop time |
| `duration_min`, `stop_count` | Trip duration and number of stops |

Trip IDs are unique across services. For example, SBT weekday and weekend trips use different identifiers.

### `stop_times.csv`

One row per trip and stop.

| Column | Description |
|---|---|
| `trip_id` | Trip reference |
| `route_id`, `direction`, `service` | Route, direction, and service |
| `seq` | Stop sequence |
| `stop_id`, `stop_name` | Individual stop reference and name |
| `time` | Scheduled arrival time |
| `is_estimated` | `0` = sourced time; `1` = estimated time |

### `stops.csv`

| Column | Description |
|---|---|
| `stop_id` | Unique Stop ID, e.g. `STP0001` |
| `name` | Standardized stop name |
| `aliases` | Alternative names |
| `group_id` | StopGroup reference |
| `lat`, `lon` | WGS84 coordinates |
| `area` | Kecamatan |
| `coord_status` | Coordinate status |
| `moovit_stop_ids` | Original Moovit stop identifiers |
| `routes` | Routes serving the stop |

### `route_stops.csv`

| Column | Description |
|---|---|
| `route_id`, `direction` | Route and direction |
| `seq` | Stop order |
| `stop_id`, `stop_name` | Stop reference |
| `distance_from_prev_km` | Estimated distance from previous stop |
| `travel_min_from_prev` | Estimated travel time from previous stop |

### `stop_groups.csv`

| Column | Description |
|---|---|
| `group_id` | Unique StopGroup identifier |
| `name` | Group name |
| `lat`, `lon` | Group coordinates |
| `stop_count`, `diameter_m` | Number of stops and group diameter |
| `stop_ids` | Member Stop IDs |
| `routes`, `route_count` | Routes serving the group |

### `fares.csv`

| Column | Description |
|---|---|
| `operator_id` | Operator reference |
| `passenger_type` | Passenger category |
| `label` | Passenger category label |
| `amount` | Fare in Indonesian rupiah |
| `transfer_window_min` | Transfer validity period |
| `conditions` | Fare conditions |
| `source` | Information source |

### `excluded_routes.csv`

Contains routes excluded from the active dataset and the reason for exclusion, including K3L and K2L.

## 6. Data Processing Pipeline

Run commands from the repository root.

```bash
python data/scripts/build_db.py
python data/scripts/build_times.py
```

The first script generates operators, routes, stops, StopGroups, route-stop relationships, schedules, and fares.

The second script generates scheduled trips and stop-time records.

The legacy mapping file `raw/legacy_stop_id_map.csv` is required by the revised stop-building process to preserve existing Stop IDs and StopGroup IDs.

The mapping-generation utility `scripts/create_legacy_stop_map.py` is intended for controlled maintenance using the legacy baseline. It should not be regenerated without the corresponding baseline dataset.

### Processing Rules

1. Raw Moovit stops are identified using their original source IDs.
2. Stops with distinct identities are retained as individual Stop records.
3. Duplicate source records representing the same stop identity may be merged.
4. Stop IDs are allocated using legacy identity mapping rather than alphabetical order alone.
5. StopGroups are generated using geographical proximity and the grouping rules in `build_db.py`.
6. Consecutive-stop distances are calculated using straight-line distance multiplied by a road-distance factor of 1.3.
7. Timetable data is processed into individual trips and stop-time records.
8. Missing timetable positions are estimated and marked with `is_estimated = 1`.

## 7. Validation

The processed dataset is checked for:

- Unique Stop IDs.
- Preserved legacy Stop identities.
- Valid StopGroup references.
- Valid route-stop references.
- Consistent stop names between master stops and route-stop records.
- Unique trip IDs across services.
- Complete trip-to-stop-time references.
- Consistent schedule and timetable structure.
- StopGroup diameter within the configured maximum.

The current dataset validation snapshot includes:

| Validation | Result |
|---|---:|
| Stops | 883 |
| Legacy Stop IDs preserved | 832 |
| Newly separated Stop IDs | 51 |
| StopGroups | 514 |
| Route-stop visits | 1,201 |
| Scheduled trips | 1,870 |
| Stop-time records | 72,756 |
| Duplicate Stop IDs | 0 |
| Missing StopGroup mappings | 0 |
| Route-stop name mismatches | 0 |

## 8. Known Limitations

- Timetables represent planned schedules, not real-time vehicle positions.
- Some stop times are estimated where source timetable positions are missing.
- Distances are approximated using a road-distance factor.
- Fare information is based on published sources and may not reflect temporary promotions.
- R5 is listed under Suroboyo Bus by Moovit, although some sources refer to it as Wira Wiri FD01.
- The reported FD3 weekend extension to Gunung Anyar Mangrove Park is not included because it is absent from the Moovit dataset.