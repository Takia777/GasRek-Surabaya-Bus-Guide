"""Temporary rules, used only until Fathiya's rules module (rules/engine.py) is ready.

Same input and output as the rules module described in docs/api-contract.md
("Rules module"), so swapping it out needs no change in the backend.
Rules covered here: R1-R3 (fare), R5 (hide buses that already left),
R6-R7 (status and message), R9-R11 (filters and ordering).
R4 and R12 (times) are already applied by the backend from the real timetable.
"""
from __future__ import annotations

MAX_ROUTES_ALL = 8
MSG_ENDED = "Sisa rute hari ini sudah habis, tunggu besok"
MSG_NONE = "Tidak ada rute untuk tujuan tersebut"


def _m(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _fare(option, passenger_type, fares):
    table = {(f["operator_id"], f["passenger_type"]): f for f in fares}
    total, window_start, window_len = 0, None, 0
    for leg in option["legs"]:
        f = table[(leg["operator_id"], passenger_type)]
        dep = _m(leg["departure_time"])
        if window_start is not None and dep - window_start <= window_len:
            continue  # R2: free transfer inside the ticket window
        total += int(f["amount"])  # R1, R3 (free types have amount 0)
        window_start, window_len = dep, int(f["transfer_window_min"])
    return total


def evaluate(payload: dict) -> dict:
    req_min = _m(payload["departure_time"])
    routes = []
    for opt in payload["options"]:
        if _m(opt["legs"][0]["departure_time"]) < req_min:  # R5
            continue
        dep, arr = opt["legs"][0]["departure_time"], opt["legs"][-1]["arrival_time"]
        routes.append({
            "id": opt["id"],
            "departure_time": dep,
            "arrival_time": arr,
            "duration_min": _m(arr) - _m(dep),
            "transfers": len(opt["legs"]) - 1,
            "fare": _fare(opt, payload["passenger_type"], payload["fares"]),
        })

    if not routes:  # R6, R7
        status = "ended_today" if payload["has_candidate_paths"] else "no_route"
        return {"status": status, "message": MSG_ENDED if status == "ended_today" else MSG_NONE, "routes": []}

    flt = payload.get("filter", "all")
    if flt == "fastest":  # R9: arrives first; ties: shorter trip, then fewer transfers (R11)
        routes = [min(routes, key=lambda r: (_m(r["arrival_time"]), r["duration_min"], r["transfers"]))]
    elif flt == "cheapest":  # R10: lowest fare; ties: arrives first, then fewer transfers
        routes = [min(routes, key=lambda r: (r["fare"], _m(r["arrival_time"]), r["transfers"]))]
    else:
        def dominated(r, k):  # k leaves no earlier, arrives no later, and is no worse otherwise
            return (k is not r and _m(k["departure_time"]) >= _m(r["departure_time"])
                    and _m(k["arrival_time"]) <= _m(r["arrival_time"])
                    and k["transfers"] <= r["transfers"] and k["fare"] <= r["fare"]
                    and (k["departure_time"], k["arrival_time"], k["transfers"], k["fare"])
                    != (r["departure_time"], r["arrival_time"], r["transfers"], r["fare"]))
        kept = [r for r in routes if not any(dominated(r, k) for k in routes)]
        unique = {}
        for r in kept:  # identical times and transfers: keep one
            unique.setdefault((r["departure_time"], r["arrival_time"], r["transfers"]), r)
        routes = sorted(unique.values(), key=lambda r: (_m(r["departure_time"]), r["transfers"], r["duration_min"]))
        routes = routes[:MAX_ROUTES_ALL]
    return {"status": "ok", "message": None, "routes": routes}
