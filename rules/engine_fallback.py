"""The rules of rules/gasrek.pl written again in Python.

Used by the backend only when PySwip / SWI-Prolog cannot run (for example on a
laptop without SWI-Prolog), so a demo never stops. Same function, same input and
output as rules/engine.py; gasrek.pl stays the knowledge base of record.
Each function names the Prolog predicate it mirrors.
"""
from __future__ import annotations

import math

VALID_FILTERS = ("all", "fastest", "cheapest")
FARE_BY_TYPE = {"general": 5000, "student": 2500, "elderly": 0, "child": 0, "disabled": 0, "veteran": 0}
TICKET_VALIDITY_MIN = 120
MSG_NO_ROUTE = "Tidak ada rute untuk tujuan tersebut"
MSG_ENDED = "Sisa rute hari ini sudah habis, tunggu besok"


def to_min(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def to_hhmm(minutes):
    minutes = int(round(minutes)) % 1440
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


# R4 + R5: next_departure/6
def next_departure(first, last, headway, offset, not_before):
    if headway <= 0:
        return None
    n = math.floor((last - first) / headway)
    for k in range(n + 1):
        dep = first + k * headway + offset
        if dep >= not_before:
            return dep
    return None


# R12: transfer_wait/7
def transfer_wait(first, last, headway, offset, arrive):
    dep = next_departure(first, last, headway, offset, arrive)
    return None if dep is None else (dep - arrive, dep)


# R1-R3 (+R2): trip_fare/3 with count_tickets/3 and drop_covered/3
def _count_tickets(board_times):
    if not board_times:
        return 0
    limit = board_times[0] + TICKET_VALIDITY_MIN
    rest = board_times[1:]
    i = 0
    while i < len(rest) and rest[i] < limit:
        i += 1
    return 1 + _count_tickets(rest[i:])


def trip_fare(passenger_type, board_times):
    return FARE_BY_TYPE[passenger_type] * _count_tickets(list(board_times))


# R6 / R7: search_status/4
def search_status(n_candidates, n_routes):
    if n_candidates == 0:
        return "no_route", MSG_NO_ROUTE
    if n_routes == 0:
        return "ended_today", MSG_ENDED
    return "ok", None


# R9-R11: filter_routes/3 (keysort is stable, like sorted)
def filter_routes(filter_name, routes, search_min=None):
    """search_min given: rank by minutes from the search time to arrival, as engine.py does."""
    if not routes or filter_name == "all":
        return routes
    def dur(r):
        return r["duration_min"] if search_min is None else to_min(r["arrival_time"]) - search_min
    if filter_name == "fastest":
        key = lambda r: (dur(r), r["transfers"])
    else:
        key = lambda r: (r["fare"], dur(r), r["transfers"])
    return [sorted(routes, key=key)[0]]


def _build_route(candidate, search_min, passenger_type):
    legs_out, board_times, arrive = [], [], None
    for i, leg in enumerate(candidate["legs"]):
        first, last = to_min(leg["first_departure"]), to_min(leg["last_departure"])
        headway, board_off, alight_off = leg["headway_min"], leg["board_offset_min"], leg["alight_offset_min"]
        if i == 0:
            dep = next_departure(first, last, headway, board_off, search_min)
        else:
            hit = transfer_wait(first, last, headway, board_off, arrive + leg.get("walk_min_from_previous", 0))
            dep = None if hit is None else hit[1]
        if dep is None:
            return None
        arrive = dep + (alight_off - board_off)
        board_times.append(dep)
        legs_out.append({
            "route_id": leg["route_id"], "operator": leg["operator"], "direction": leg["direction"],
            "board_stop": leg["board_stop"], "alight_stop": leg["alight_stop"],
            "departure_time": to_hhmm(dep), "arrival_time": to_hhmm(arrive),
            "stops": leg["stops"], "distance_km": leg["distance_km"],
        })
    return {
        "departure_time": to_hhmm(board_times[0]),
        "arrival_time": to_hhmm(arrive),
        "duration_min": int(round(arrive - board_times[0])),
        "transfers": len(candidate["legs"]) - 1,
        "fare": trip_fare(passenger_type, board_times),
        "distance_km": round(sum(l["distance_km"] for l in candidate["legs"]), 1),
        "legs": legs_out,
    }


def evaluate(candidates, search_time, passenger_type, filter_name="all"):
    if filter_name not in VALID_FILTERS:
        raise ValueError(f"unknown filter: {filter_name}")
    search_min = to_min(search_time)
    routes = [r for c in candidates if (r := _build_route(c, search_min, passenger_type)) is not None]
    status, message = search_status(len(candidates), len(routes))
    return {"status": status, "message": message, "routes": filter_routes(filter_name, routes, search_min)}
