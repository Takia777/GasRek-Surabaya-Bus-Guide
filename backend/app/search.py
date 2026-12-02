"""One route search: graph → timetable → rules → alternative stop."""
from __future__ import annotations

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from .config import settings
from .data import Network, services_for, to_hhmm, to_min
from . import rules_client

TRANSFER_BUFFER_MIN = 2   # minimum time to change buses, on top of walking
ALTERNATIVES_PER_SIDE = 5
DEPARTURES_PER_PATH = 4
MAX_ROUTES = 8
TRANSFER_PENALTY_MIN = 10
PASSENGER_TYPES = {"general", "student", "elderly", "child", "disabled", "veteran"}
FILTERS = {"all", "fastest", "cheapest"}


class SearchError(ValueError):
    pass


def today() -> date:
    return datetime.now(ZoneInfo(settings.timezone)).date()


def validate(net: Network, req: dict) -> None:
    for key in ("origin_stop_id", "destination_stop_id"):
        if req.get(key) not in net.stops:
            raise SearchError(f"Halte {req.get(key)!r} tidak ditemukan")
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", req.get("departure_time", "")):
        raise SearchError("Jam berangkat harus berformat HH:MM, misalnya 07:30")
    if req.get("passenger_type", "general") not in PASSENGER_TYPES:
        raise SearchError("Jenis penumpang tidak dikenal")
    if req.get("filter", "all") not in FILTERS:
        raise SearchError("Filter harus all, fastest, atau cheapest")
    if req["origin_stop_id"] == req["destination_stop_id"]:
        raise SearchError("Halte asal dan tujuan sama")


def time_candidate(net, cand, start_min, services):
    """Puts real departures on each leg (R4, R12). None when a leg has no bus left today."""
    ready, legs = start_min, []
    for i, leg in enumerate(cand["legs"]):
        ready += leg["walk_before_min"] + (TRANSFER_BUFFER_MIN if i else 0)
        hit = net.next_trip(leg["route_id"], leg["direction"], leg["board_seq"], leg["alight_seq"], ready, services)
        if hit is None:
            return None
        trip, dep, arr = hit
        legs.append(dict(leg, trip_id=trip, dep=dep, arr=arr))
        ready = arr
    return legs


def _leg_out(net, leg):
    rows = net.leg_stops(leg["route_id"], leg["direction"], leg["board_seq"], leg["alight_seq"])
    route = net.routes[leg["route_id"]]
    return {
        "route_id": leg["route_id"],
        "operator": net.operators[route["operator_id"]],
        "direction": net.direction_label(leg["route_id"], leg["direction"]),
        "board_stop": {"stop_id": leg["board_stop_id"], "name": net.stops[leg["board_stop_id"]]["name"]},
        "alight_stop": {"stop_id": leg["alight_stop_id"], "name": net.stops[leg["alight_stop_id"]]["name"]},
        "departure_time": to_hhmm(leg["dep"]),
        "arrival_time": to_hhmm(leg["arr"]),
        "walk_before_min": leg["walk_before_min"],
        "stops": [net.stop_public(r["stop_id"]) for r in rows],
        "distance_km": round(rows[-1]["cum_km"] - rows[0]["cum_km"], 2),
    }


def _schedule(net, route_id, direction, services):
    """First/last departure and headway of one route direction for today's day type."""
    day_type = "weekday" if "weekday" in services else "saturday" if "saturday" in services else "sunday"
    rows = net.schedules.get((route_id, direction), {})
    row = rows.get(day_type) or next(iter(rows.values()), None)
    if row:
        return row["first_departure"], row["last_departure"], float(row["headway_min"])
    r = net.routes[route_id]
    return r["first_departure"], r["last_departure"], float(r["headway_min"])


def rules_candidates(net, cands, services):
    """Graph candidates in the input format of rules/engine.py (see rules/README.md)."""
    out = []
    for cand in cands:
        legs = []
        for leg in cand["legs"]:
            first, last, headway = _schedule(net, leg["route_id"], leg["direction"], services)
            rows = net.leg_stops(leg["route_id"], leg["direction"], leg["board_seq"], leg["alight_seq"])
            legs.append({
                "route_id": leg["route_id"],
                "operator": net.operators[net.routes[leg["route_id"]]["operator_id"]],
                "direction": net.direction_label(leg["route_id"], leg["direction"]),
                "first_departure": first, "last_departure": last, "headway_min": headway,
                "board_stop": {"stop_id": leg["board_stop_id"], "name": net.stops[leg["board_stop_id"]]["name"]},
                "alight_stop": {"stop_id": leg["alight_stop_id"], "name": net.stops[leg["alight_stop_id"]]["name"]},
                "board_offset_min": rows[0]["cum_min"], "alight_offset_min": rows[-1]["cum_min"],
                # changing buses takes at least TRANSFER_BUFFER_MIN on top of walking
                "walk_min_from_previous": leg["walk_before_min"] + (TRANSFER_BUFFER_MIN if legs else 0),
                "distance_km": round(rows[-1]["cum_km"] - rows[0]["cum_km"], 2),
                "stops": [net.stop_public(r["stop_id"]) for r in rows],
            })
        out.append({"legs": legs, "walk_after_min": cand["walk_after_min"]})
    return out


def _tidy(routes, flt):
    """'all' can hold one route per candidate path: drop repeats and slower copies, earliest first."""
    if flt != "all":
        return routes
    best = {}
    for r in routes:
        key = (r["departure_time"], r["arrival_time"], r["transfers"])
        if key not in best:
            best[key] = r
    routes = list(best.values())

    def eff(r):  # arrival with 10 minutes added per transfer: an extra bus must save real time
        return to_min(r["arrival_time"]) + TRANSFER_PENALTY_MIN * r["transfers"]

    kept = [r for r in routes if not any(
        k is not r and k["departure_time"] >= r["departure_time"] and eff(k) <= eff(r)
        and k["transfers"] <= r["transfers"] + 1 and k["fare"] <= r["fare"]
        and (k["departure_time"], k["arrival_time"], k["transfers"]) != (r["departure_time"], r["arrival_time"], r["transfers"])
        for k in routes)]
    kept.sort(key=lambda r: (r["departure_time"], r["arrival_time"], r["transfers"]))
    return kept[:MAX_ROUTES]


def run_search(net: Network, graph, req: dict, day: date | None = None, with_alternative=True) -> dict:
    validate(net, req)
    req = {"passenger_type": "general", "filter": "all", **req}
    services = services_for(day or today())
    cands = graph.candidate_paths(req["origin_stop_id"], req["destination_stop_id"], settings.max_transfers)

    if rules_client.style == "candidates":
        decided = rules_client.evaluate(rules_candidates(net, cands, services), req["departure_time"],
                                        req["passenger_type"], req["filter"])
        routes = _tidy(decided["routes"], req["filter"])
    else:
        routes, decided = _timetable_search(net, cands, req, services)

    result = {"status": decided["status"], "message": decided["message"], "routes": routes, "alternative_stop": None}
    if with_alternative and result["status"] in ("ended_today", "no_route"):
        result["alternative_stop"] = find_alternative(net, graph, req, day)
    return result


def _timetable_search(net, cands, req, services):
    """Interim path: real per-trip times from stop_times.csv, rules from interim_rules.py."""
    start = to_min(req["departure_time"])
    timed = {}
    for cand in cands:
        t = start
        for _ in range(DEPARTURES_PER_PATH):
            legs = time_candidate(net, cand, t, services)
            if not legs:
                break
            key = tuple((l["route_id"], l["direction"], l["trip_id"], l["board_stop_id"]) for l in legs)
            timed.setdefault(key, (legs, cand["walk_after_min"]))
            t = legs[0]["dep"] - cand["legs"][0]["walk_before_min"] + 1
    options = []
    for i, (legs, _) in enumerate(timed.values()):
        options.append({"id": i, "legs": [{
            "route_id": l["route_id"], "operator_id": net.routes[l["route_id"]]["operator_id"],
            "departure_time": to_hhmm(l["dep"]), "arrival_time": to_hhmm(l["arr"]),
            "walk_before_min": l["walk_before_min"],
        } for l in legs]})
    decided = rules_client.evaluate({
        "departure_time": req["departure_time"], "passenger_type": req["passenger_type"],
        "filter": req["filter"], "has_candidate_paths": bool(cands),
        "options": options, "fares": net.fares,
    })
    legs_by_id = dict(enumerate(timed.values()))
    routes = []
    for r in decided["routes"]:
        raw_legs, walk_after = legs_by_id[r["id"]]
        legs = [_leg_out(net, l) for l in raw_legs]
        routes.append({
            "departure_time": r["departure_time"], "arrival_time": r["arrival_time"],
            "duration_min": r["duration_min"], "transfers": r["transfers"], "fare": r["fare"],
            "distance_km": round(sum(l["distance_km"] for l in legs), 2),
            "walk_after_min": walk_after, "legs": legs,
        })
    return routes, decided


def find_alternative(net, graph, req, day):
    """R8: nearest stop within the radius from which a bus is still available.

    Looks near the destination first, then near the origin."""
    for side, key in (("destination", "destination_stop_id"), ("origin", "origin_stop_id")):
        s = net.stops[req[key]]
        near = graph.nearest_stops(s["lat"], s["lon"], settings.alternative_radius_m,
                                   ALTERNATIVES_PER_SIDE, exclude_group=s["group_id"])
        for n in near:
            trial = dict(req, **{key: n["stop_id"]})
            if trial["origin_stop_id"] == trial["destination_stop_id"]:
                continue
            res = run_search(net, graph, trial, day, with_alternative=False)
            if res["status"] == "ok":
                out = net.stop_public(n["stop_id"])
                out.update(distance_m=n["distance_m"], replaces=side)
                return out
    return None
