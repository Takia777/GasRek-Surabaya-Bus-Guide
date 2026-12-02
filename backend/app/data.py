"""Network data loaded once from data/processed/ (and ontology/inferred/ when available).

The graph (Neo4j or the in-memory copy) finds candidate paths. This module holds
the details the graph does not need to search: stop names and coordinates, the
order of stops on each route, distances, and the real timetable (stop_times.csv).
"""
from __future__ import annotations

import bisect
import csv
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

WALK_M_PER_MIN = 80  # 4.8 km/h
SERVICES_BY_WEEKDAY = {
    0: {"daily", "weekday"}, 1: {"daily", "weekday"}, 2: {"daily", "weekday"},
    3: {"daily", "weekday"}, 4: {"daily", "weekday"},
    5: {"daily", "saturday", "weekend"}, 6: {"daily", "sunday", "weekend"},
}


def to_min(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def to_hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def walk_minutes(meters: float) -> int:
    return max(1, math.ceil(meters / WALK_M_PER_MIN))


def _read(path: Path):
    with open(path, encoding="utf-8-sig", newline="") as f:  # -sig: files saved by Excel/Windows start with a BOM
        return list(csv.DictReader(f))


@dataclass
class Network:
    root: Path
    stops: dict = field(default_factory=dict)
    routes: dict = field(default_factory=dict)
    operators: dict = field(default_factory=dict)
    fares: list = field(default_factory=list)
    seq: dict = field(default_factory=dict)          # (route, dir) -> [stop row dicts by seq]
    seq_index: dict = field(default_factory=dict)    # (route, dir) -> {seq: position}
    serves: dict = field(default_factory=lambda: defaultdict(list))  # stop -> [(route, dir, seq)]
    groups: dict = field(default_factory=lambda: defaultdict(list))  # group -> [stop ids]
    walk: dict = field(default_factory=lambda: defaultdict(dict))     # stop -> {stop: walk_min}
    transfer_stops: set = field(default_factory=set)
    transfer_source: str = "data/processed/stop_groups.csv"
    trip_service: dict = field(default_factory=dict)
    trip_times: dict = field(default_factory=dict)   # trip -> {seq: minute}
    departures: dict = field(default_factory=dict)   # (route, dir, seq) -> sorted [(minute, trip)]
    schedules: dict = field(default_factory=lambda: defaultdict(dict))  # (route, dir) -> {day_type: row}

    # ------------------------------------------------------------------ load
    @classmethod
    def load(cls, root: Path) -> "Network":
        net = cls(root=root)
        p = root / "data" / "processed"
        net.operators = {r["operator_id"]: r["name"] for r in _read(p / "operators.csv")}
        net.routes = {r["route_id"]: r for r in _read(p / "routes.csv")}
        net.fares = _read(p / "fares.csv")
        for r in _read(p / "schedules.csv"):
            net.schedules[(r["route_id"], r["direction"])][r["day_type"]] = r
        for r in _read(p / "stops.csv"):
            r["lat"], r["lon"] = float(r["lat"]), float(r["lon"])
            r["route_list"] = [x for x in r["routes"].split(";") if x]
            net.stops[r["stop_id"]] = r
            net.groups[r["group_id"]].append(r["stop_id"])

        by_dir = defaultdict(list)
        for r in _read(p / "route_stops.csv"):
            r["seq"] = int(r["seq"])
            r["distance_from_prev_km"] = float(r["distance_from_prev_km"] or 0)
            r["travel_min_from_prev"] = int(float(r["travel_min_from_prev"] or 0))
            by_dir[(r["route_id"], r["direction"])].append(r)
        for key, rows in by_dir.items():
            rows.sort(key=lambda x: x["seq"])
            cum_km = cum_min = 0.0
            for i, row in enumerate(rows):
                if i:
                    cum_km += row["distance_from_prev_km"]
                    cum_min += row["travel_min_from_prev"]
                row["cum_km"], row["cum_min"] = round(cum_km, 3), int(cum_min)
                net.serves[row["stop_id"]].append((key[0], key[1], row["seq"]))
            net.seq[key] = rows
            net.seq_index[key] = {row["seq"]: i for i, row in enumerate(rows)}

        net._load_transfers(root)
        net._load_timetable(p)
        return net

    def _load_transfers(self, root: Path) -> None:
        """Walking links between stops of one group.

        Uses the ontology's inferred groups when Nashwa's export exists, so the
        graph follows the reasoner. Until then it uses data/processed/stop_groups.csv.
        """
        inferred = root / "ontology" / "inferred"
        groups = dict(self.groups)
        if (inferred / "stop_groups.csv").exists():
            groups = defaultdict(list)
            for r in _read(inferred / "stop_groups.csv"):
                groups[r.get("stop_group_id") or r["group_id"]].append(r["stop_id"])
            self.transfer_source = "ontology/inferred/stop_groups.csv"
        if (inferred / "transfer_stops.csv").exists():
            self.transfer_stops = {r["stop_id"] for r in _read(inferred / "transfer_stops.csv")}
        else:
            routes_at = defaultdict(set)
            for s, items in self.serves.items():
                for g in [self.stops[s]["group_id"]]:
                    routes_at[g] |= {i[0] for i in items}
            self.transfer_stops = {s for s, st in self.stops.items() if len(routes_at[st["group_id"]]) >= 2}
        for members in groups.values():
            for a in members:
                for b in members:
                    if a != b and a in self.stops and b in self.stops:
                        sa, sb = self.stops[a], self.stops[b]
                        self.walk[a][b] = walk_minutes(haversine_m(sa["lat"], sa["lon"], sb["lat"], sb["lon"]))

    def _load_timetable(self, p: Path) -> None:
        for r in _read(p / "trips.csv"):
            self.trip_service[r["trip_id"]] = r["service"]
        deps = defaultdict(list)
        for r in _read(p / "stop_times.csv"):
            m, seq = to_min(r["time"]), int(r["seq"])
            self.trip_times.setdefault(r["trip_id"], {})[seq] = m
            deps[(r["route_id"], r["direction"], seq)].append((m, r["trip_id"]))
        for k, v in deps.items():
            v.sort()
        self.departures = dict(deps)

    # --------------------------------------------------------------- helpers
    def access(self, stop_id: str) -> dict:
        """The stop itself (0 min) plus stops of its group reachable on foot."""
        out = {stop_id: 0}
        out.update(self.walk.get(stop_id, {}))
        return out

    def row(self, route_id, direction, seq):
        key = (route_id, direction)
        return self.seq[key][self.seq_index[key][seq]]

    def leg_stops(self, route_id, direction, board_seq, alight_seq):
        key = (route_id, direction)
        i, j = self.seq_index[key][board_seq], self.seq_index[key][alight_seq]
        return self.seq[key][i:j + 1]

    def direction_label(self, route_id, direction) -> str:
        rows = self.seq[(route_id, direction)]
        return f"{rows[0]['stop_name']} → {rows[-1]['stop_name']}"

    def next_trip(self, route_id, direction, board_seq, alight_seq, ready_min, services):
        """Earliest trip that leaves board_seq at or after ready_min and reaches alight_seq."""
        lst = self.departures.get((route_id, direction, board_seq), [])
        i = bisect.bisect_left(lst, (ready_min, ""))
        for m, trip in lst[i:]:
            if self.trip_service[trip] not in services:
                continue
            arr = self.trip_times[trip].get(alight_seq)
            if arr is not None and arr >= m:
                return trip, m, arr
        return None

    def operators_at(self, stop_id) -> list:
        ops = []
        for r in self.stops[stop_id]["route_list"]:
            name = self.operators[self.routes[r]["operator_id"]]
            if name not in ops:
                ops.append(name)
        return ops

    def stop_public(self, stop_id, with_details=False) -> dict:
        s = self.stops[stop_id]
        out = {"stop_id": stop_id, "name": s["name"]}
        if with_details:
            out.update(group_id=s["group_id"], operators=self.operators_at(stop_id),
                       routes=s["route_list"], area=s["area"])
        out.update(lat=s["lat"], lon=s["lon"])
        return out


def services_for(day: date) -> set:
    return SERVICES_BY_WEEKDAY[day.weekday()]
