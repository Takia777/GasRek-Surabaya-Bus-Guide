"""Graph layer: candidate paths, nearest stops, stop name search.

Two implementations return the same shapes:
- Neo4jGraph runs the Cypher queries in graph/queries/ on Neo4j (the main one).
- MemoryGraph runs the same logic in Python on the CSV data. The backend uses it
  automatically when Neo4j is not reachable, so a demo never stops because the
  database is off. /health shows which one is active.

A candidate is {"legs": [...], "walk_after_min": int, "score": int}. Each leg is
{"route_id", "direction", "board_stop_id", "board_seq", "alight_stop_id",
 "alight_seq", "walk_before_min"}.
"""
from __future__ import annotations

import difflib
import re
from collections import defaultdict
from pathlib import Path

from .data import Network, haversine_m

TRANSFER_PENALTY = 10  # minutes added to the score per transfer, for ranking only
QUERY_DIR = Path(__file__).resolve().parents[2] / "graph" / "queries"


def _tokens(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).split())


def _dedupe(cands, per_pattern=2, limit=60):
    cands.sort(key=lambda c: c["score"])
    seen, out = defaultdict(int), []
    for c in cands:
        pattern = tuple((l["route_id"], l["direction"]) for l in c["legs"])
        if seen[pattern] >= per_pattern:
            continue
        seen[pattern] += 1
        out.append(c)
        if len(out) >= limit:
            break
    return out


class MemoryGraph:
    name = "memory"

    def __init__(self, net: Network):
        self.net = net

    def candidate_paths(self, origin, destination, max_transfers=2, limit=60):
        net = self.net
        dest_access = net.access(destination)
        # positions on each route direction from which the destination is reachable
        dest_pos = defaultdict(list)
        for s, w in dest_access.items():
            for r, d, seq in net.serves.get(s, []):
                dest_pos[(r, d)].append((seq, s, w))
        cands = []

        def cum(r, d, seq):
            return net.row(r, d, seq)["cum_min"]

        origin_group = net.stops[origin]["group_id"]

        def group(stop_id):
            return net.stops[stop_id]["group_id"]

        def extend(board_points, legs, used_routes, ride, passed):
            """passed = every stop group the earlier buses went through; a later bus may not
            stop there again, so a path never doubles back (one-way loops stay possible)."""
            depth = len(legs)
            for b, walk_b in board_points.items():
                if depth and group(b) in passed - {group(legs[-1]["alight_stop_id"])}:
                    continue
                for r, d, bseq in net.serves.get(b, []):
                    if (r, d) in used_routes:  # the same route back the other way is allowed
                        continue
                    base = {"route_id": r, "direction": d, "board_stop_id": b,
                            "board_seq": bseq, "walk_before_min": walk_b}
                    for aseq, a, walk_a in dest_pos.get((r, d), []):
                        if (aseq > bseq and cum(r, d, aseq) > cum(r, d, bseq)
                                and (not depth or group(a) not in passed)):
                            leg = dict(base, alight_stop_id=a, alight_seq=aseq)
                            t = ride + walk_b + cum(r, d, aseq) - cum(r, d, bseq)
                            cands.append({"legs": legs + [leg], "walk_after_min": walk_a,
                                          "score": t + walk_a + TRANSFER_PENALTY * depth})
                    if depth >= max_transfers:
                        continue
                    this_leg = {group(b)}
                    for row in net.seq[(r, d)]:
                        if row["seq"] <= bseq:
                            continue
                        g = group(row["stop_id"])
                        this_leg = this_leg | {g}
                        if row["stop_id"] in dest_access or g in passed or row["cum_min"] <= cum(r, d, bseq):
                            continue
                        leg = dict(base, alight_stop_id=row["stop_id"], alight_seq=row["seq"])
                        t = ride + walk_b + row["cum_min"] - cum(r, d, bseq)
                        extend(net.access(row["stop_id"]), legs + [leg], used_routes | {(r, d)}, t,
                               passed | this_leg)

        extend(net.access(origin), [], frozenset(), 0, frozenset({origin_group}))
        return _dedupe(cands, limit=limit)

    def nearest_stops(self, lat, lon, radius_m=1000, limit=10, exclude_group=None):
        out = []
        for s in self.net.stops.values():
            if exclude_group and s["group_id"] == exclude_group:
                continue
            dist = haversine_m(lat, lon, s["lat"], s["lon"])
            if dist <= radius_m:
                out.append((round(dist), s["stop_id"]))
        out.sort()
        return [{"stop_id": sid, "distance_m": d} for d, sid in out[:limit]]

    def search_stops(self, q, limit=10):
        return search_stops_local(self.net, q, limit)

    def ping(self):
        return False


def search_stops_local(net: Network, q: str, limit: int = 10):
    """Name and alias search that tolerates small typos."""
    return [sid for _, sid in search_stops_scored(net, q, limit)]


def search_stops_scored(net: Network, q: str, limit: int = 10):
    """Like search_stops_local, with the match score: 3 exact, 2.5 starts with, 2 contains,
    1.8 all words present, below 1 typo match."""
    qn = _tokens(q)
    if not qn:
        return []
    scored = []
    for s in net.stops.values():
        names = [_tokens(s["name"])] + [_tokens(a) for a in s["aliases"].split(";") if a]
        best = 0.0
        for n in names:
            if n == qn:
                score = 3.0
            elif n.startswith(qn):
                score = 2.5
            elif qn in n:
                score = 2.0
            elif all(t in n for t in qn.split()):
                score = 1.8
            else:
                score = difflib.SequenceMatcher(None, qn, n).ratio()
                if score < 0.72:
                    score = 0
            best = max(best, score)
        if best:
            scored.append((-best, s["name"], s["stop_id"]))
    scored.sort()
    return [(-neg, sid) for neg, _, sid in scored[:limit]]


class Neo4jGraph:
    name = "neo4j"

    def __init__(self, uri, user, password, net: Network):
        from neo4j import GraphDatabase  # imported here so memory mode works without the driver
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.net = net
        self.q = {f.stem: f.read_text(encoding="utf-8") for f in QUERY_DIR.glob("*.cypher")}

    def ping(self):
        try:
            self.driver.verify_connectivity()
            return True
        except Exception:
            return False

    def _run(self, name, **params):
        with self.driver.session() as s:
            return [r.data() for r in s.run(self.q[name], **params)]

    def candidate_paths(self, origin, destination, max_transfers=2, limit=60):
        cands = []
        names = ["candidate_paths_direct", "candidate_paths_1_transfer", "candidate_paths_2_transfers"]
        for n in names[: max_transfers + 1]:
            for r in self._run(n, origin=origin, destination=destination, limit=limit):
                cands.append({"legs": r["legs"], "walk_after_min": r["walk_after_min"], "score": r["score"]})
        return _dedupe(cands, limit=limit)

    def nearest_stops(self, lat, lon, radius_m=1000, limit=10, exclude_group=None):
        return self._run("nearest_stops", lat=lat, lon=lon, radius_m=radius_m,
                         limit=limit, exclude_group=exclude_group or "")

    def search_stops(self, q, limit=10):
        rows = self._run("search_stops", q=_tokens(q), limit=limit)
        ids = [r["stop_id"] for r in rows]
        if len(ids) < limit:  # typo tolerance, which plain Cypher does not have
            ids += [s for s in search_stops_local(self.net, q, limit) if s not in ids]
        return ids[:limit]


def make_graph(settings, net: Network):
    backend = settings.graph_backend.lower()

    if backend == "memory":
        return MemoryGraph(net)

    if backend not in {"neo4j", "auto"}:
        raise ValueError(
            f"Unsupported GRAPH_BACKEND: {backend}"
        )

    try:
        graph = Neo4jGraph(
            settings.neo4j_uri,
            settings.neo4j_user,
            settings.neo4j_password,
            net
        )

        if graph.ping():
            return graph

        raise ConnectionError("Neo4j connection failed.")

    except Exception as exc:
        if backend == "neo4j":
            raise RuntimeError(
                "GRAPH_BACKEND is set to neo4j, "
                "but the database connection failed."
            ) from exc

        return MemoryGraph(net)
