
"""Validate ontology CSV exports against the processed source data."""

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
INFERRED = ROOT / "ontology" / "inferred"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def split_ids(value):
    return {item for item in value.split("|") if item}


def source_maps():
    stops = {
        row["stop_id"]: row
        for row in read_csv(PROCESSED / "stops.csv")
    }

    stop_routes = defaultdict(set)
    group_routes = defaultdict(set)

    for row in read_csv(PROCESSED / "route_stops.csv"):
        stop_id = row["stop_id"]
        route_id = row["route_id"]
        group_id = stops[stop_id]["group_id"]

        stop_routes[stop_id].add(route_id)
        group_routes[group_id].add(route_id)

    return stops, stop_routes, group_routes


def test_transfer_stops_match_source_route_connections():
    stops, stop_routes, _ = source_maps()
    exported = read_csv(INFERRED / "transfer_stops.csv")

    exported_ids = [row["stop_id"] for row in exported]

    # Every exported stop ID must be unique.
    assert len(exported_ids) == len(set(exported_ids))

    # A TransferStop must be served by at least two distinct routes.
    expected_ids = {
        stop_id
        for stop_id, routes in stop_routes.items()
        if len(routes) >= 2
    }

    assert set(exported_ids) == expected_ids

    for row in exported:
        stop_id = row["stop_id"]
        source = stops[stop_id]
        routes = stop_routes[stop_id]

        assert row["stop_name"] == source["name"]
        assert row["stop_group_id"] == source["group_id"]
        assert int(row["route_count"]) == len(routes)
        assert split_ids(row["route_ids"]) == routes


def test_stop_group_export_maps_every_source_stop_once():
    stops, _, _ = source_maps()

    exported = read_csv(INFERRED / "stop_groups.csv")
    exported_stop_ids = [row["stop_id"] for row in exported]

    # Every source stop must occur exactly once in the mapping.
    assert len(exported_stop_ids) == len(set(exported_stop_ids))

    # All source stops must be represented.
    assert set(exported_stop_ids) == set(stops)

    for row in exported:
        source = stops[row["stop_id"]]

        assert row["stop_group_id"] == source["group_id"]
        assert row["stop_name"] == source["name"]
        assert row["stop_group_name"]


def test_stop_group_route_aggregation_matches_source_routes():
    _, stop_routes, group_routes = source_maps()

    exported = read_csv(INFERRED / "stop_groups.csv")

    for row in exported:
        stop_id = row["stop_id"]
        group_id = row["stop_group_id"]

        expected_stop_routes = stop_routes.get(stop_id, set())
        expected_group_routes = group_routes.get(group_id, set())

        # Validate routes serving each individual stop.
        assert int(row["stop_route_count"]) == len(expected_stop_routes)
        assert split_ids(row["stop_route_ids"]) == expected_stop_routes

        # Validate aggregated routes serving the whole StopGroup.
        assert int(row["group_route_count"]) == len(expected_group_routes)
        assert split_ids(row["group_route_ids"]) == expected_group_routes

        expected_flag = "yes" if len(expected_group_routes) >= 2 else "no"

        assert row["is_multi_route_group"] == expected_flag
