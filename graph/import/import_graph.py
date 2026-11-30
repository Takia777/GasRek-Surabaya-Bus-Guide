"""Load the GasRek! network into Neo4j, from an empty database.

Run from the repo root (Neo4j Desktop must be running, password in .env):

    python graph/import/import_graph.py --reset

--reset deletes everything in the database first, so the import can be repeated.
Stop groups and transfer stops come from ontology/inferred/ when Nashwa's export
is there, otherwise from data/processed/stop_groups.csv (the script says which).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.config import settings  # noqa: E402  (reads .env)
from backend.app.data import Network, haversine_m  # noqa: E402

BATCH = 500

SCHEMA = [
    "CREATE CONSTRAINT stop_id IF NOT EXISTS FOR (s:Stop) REQUIRE s.stop_id IS UNIQUE",
    "CREATE CONSTRAINT route_id IF NOT EXISTS FOR (r:Route) REQUIRE r.route_id IS UNIQUE",
    "CREATE CONSTRAINT operator_id IF NOT EXISTS FOR (o:Operator) REQUIRE o.operator_id IS UNIQUE",
    "CREATE INDEX stop_group IF NOT EXISTS FOR (s:Stop) ON (s.group_id)",
    "CREATE POINT INDEX stop_location IF NOT EXISTS FOR (s:Stop) ON (s.location)",
]


def batches(rows):
    for i in range(0, len(rows), BATCH):
        yield rows[i:i + BATCH]


def run(session, query, rows=None):
    if rows is None:
        session.run(query).consume()
        return
    for chunk in batches(rows):
        session.run(query, rows=chunk).consume()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reset", action="store_true", help="delete all nodes before importing")
    args = ap.parse_args()

    from neo4j import GraphDatabase

    net = Network.load(ROOT)
    driver = GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
    driver.verify_connectivity()
    print(f"Connected to {settings.neo4j_uri}")
    print(f"Stop groups and transfer stops from: {net.transfer_source}")

    operators = [{"operator_id": k, "name": v} for k, v in net.operators.items()]
    routes = [{
        "route_id": r["route_id"], "operator_id": r["operator_id"], "operator": net.operators[r["operator_id"]],
        "name": r["name"], "first_departure": r["first_departure"], "last_departure": r["last_departure"],
        "headway_min": float(r["headway_min"]), "trip_duration_min": int(float(r["trip_duration_min"] or 0)),
        "source_url": r["source_url"],
    } for r in net.routes.values()]
    stops = [{
        "stop_id": s["stop_id"], "name": s["name"], "aliases": s["aliases"], "group_id": s["group_id"],
        "area": s["area"], "lat": s["lat"], "lon": s["lon"], "routes": s["route_list"],
        "is_transfer": s["stop_id"] in net.transfer_stops,
    } for s in net.stops.values()]
    serves, nexts = [], []
    for (route_id, direction), rows in net.seq.items():
        for i, row in enumerate(rows):
            serves.append({"route_id": route_id, "direction": direction, "seq": row["seq"],
                           "stop_id": row["stop_id"], "cum_km": row["cum_km"], "cum_min": row["cum_min"]})
            if i:
                prev = rows[i - 1]
                nexts.append({"from": prev["stop_id"], "to": row["stop_id"], "route_id": route_id,
                              "direction": direction, "seq": prev["seq"],
                              "distance_km": row["distance_from_prev_km"],
                              "travel_min": row["travel_min_from_prev"]})
    transfers = []
    for a, targets in net.walk.items():
        for b, walk_min in targets.items():
            if a < b:  # one relationship per pair; queries match it in both directions
                sa, sb = net.stops[a], net.stops[b]
                transfers.append({"a": a, "b": b, "walk_min": walk_min,
                                  "distance_m": round(haversine_m(sa["lat"], sa["lon"], sb["lat"], sb["lon"]))})

    with driver.session() as s:
        if args.reset:
            print("Deleting existing data ...")
            while s.run("MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS c").single()["c"]:
                pass
        for q in SCHEMA:
            run(s, q)
        run(s, "UNWIND $rows AS r MERGE (o:Operator {operator_id: r.operator_id}) SET o.name = r.name", operators)
        run(s, """
            UNWIND $rows AS r
            MERGE (x:Route {route_id: r.route_id})
            SET x += r
            WITH x, r MATCH (o:Operator {operator_id: r.operator_id})
            MERGE (x)-[:OPERATED_BY]->(o)""", routes)
        run(s, """
            UNWIND $rows AS r
            MERGE (s:Stop {stop_id: r.stop_id})
            SET s.name = r.name, s.aliases = r.aliases, s.group_id = r.group_id, s.area = r.area,
                s.routes = r.routes, s.location = point({latitude: r.lat, longitude: r.lon})""", stops)
        run(s, "UNWIND $rows AS r MATCH (s:Stop {stop_id: r.stop_id}) WHERE r.is_transfer SET s:TransferStop",
            stops)
        run(s, """
            UNWIND $rows AS r
            MATCH (x:Route {route_id: r.route_id}), (s:Stop {stop_id: r.stop_id})
            CREATE (x)-[:SERVES {direction: r.direction, seq: r.seq, cum_km: r.cum_km, cum_min: r.cum_min}]->(s)""",
            serves)
        run(s, """
            UNWIND $rows AS r
            MATCH (a:Stop {stop_id: r.from}), (b:Stop {stop_id: r.to})
            CREATE (a)-[:NEXT {route_id: r.route_id, direction: r.direction, seq: r.seq,
                               distance_km: r.distance_km, travel_min: r.travel_min}]->(b)""", nexts)
        run(s, """
            UNWIND $rows AS r
            MATCH (a:Stop {stop_id: r.a}), (b:Stop {stop_id: r.b})
            CREATE (a)-[:TRANSFER {walk_min: r.walk_min, distance_m: r.distance_m}]->(b)""", transfers)

        print("\nIn the database now:")
        for rec in s.run("MATCH (n) RETURN labels(n) AS l, count(*) AS c ORDER BY c DESC"):
            print(f"  {':'.join(rec['l']):<20} {rec['c']}")
        for rec in s.run("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS c ORDER BY t"):
            print(f"  [{rec['t']}]{'':<13} {rec['c']}")
    print(f"\nExpected: {len(stops)} Stop, {len(routes)} Route, {len(operators)} Operator, "
          f"{len(serves)} SERVES, {len(nexts)} NEXT, {len(transfers)} TRANSFER, "
          f"{len(net.transfer_stops)} TransferStop")
    driver.close()


if __name__ == "__main__":
    main()
