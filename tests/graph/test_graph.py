"""Graph and search tests on the real dataset, with the in-memory graph (no Neo4j needed).

Run from the repo root:  python -m pytest tests/graph -q
"""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, graph, net
from backend.app.search import run_search

MONDAY = date(2026, 11, 23)
client = TestClient(app)


def sid(name):
    ids = [s for s, st in net.stops.items() if st["name"] == name]
    assert ids, name
    return ids[0]


def search(o, d, t, **kw):
    return run_search(net, graph, {"origin_stop_id": sid(o), "destination_stop_id": sid(d),
                                   "departure_time": t, **kw}, MONDAY)


def test_dataset_loaded():
    assert len(net.stops) == 832
    assert len(net.routes) == 16
    assert len(net.seq) == 32


def test_stop_search_and_typo():
    names = [net.stops[s]["name"] for s in graph.search_stops("tunjungan")]
    assert "Halte Tunjungan" in names
    assert graph.search_stops("kenjran")  # typo still finds Kenjeran stops


def test_direct_path():
    cands = graph.candidate_paths(sid("Terminal Purabaya"), sid("Halte ITS"))
    assert any(len(c["legs"]) == 1 for c in cands)


def test_paths_respect_max_transfers_and_order():
    cands = graph.candidate_paths(sid("Margomulyo 1"), sid("Terminal Keputih"))
    assert cands and all(len(c["legs"]) <= 3 for c in cands)
    for c in cands:
        for leg in c["legs"]:
            assert leg["alight_seq"] > leg["board_seq"]
        legs = [(l["route_id"], l["direction"]) for l in c["legs"]]
        assert len(legs) == len(set(legs))


def test_nearest_stops_within_radius():
    s = net.stops[sid("Halte ITS")]
    near = graph.nearest_stops(s["lat"], s["lon"], 1000, 10, exclude_group=s["group_id"])
    assert near and all(n["distance_m"] <= 1000 for n in near)
    assert all(net.stops[n["stop_id"]]["group_id"] != s["group_id"] for n in near)


def test_search_ok_and_times_in_order():
    r = search("Halte ITS", "Halte Tunjungan", "07:00", passenger_type="student")
    assert r["status"] == "ok" and r["routes"]
    for route in r["routes"]:
        assert route["departure_time"] >= "07:00"
        assert route["fare"] == 2500
        prev = None
        for leg in route["legs"]:
            assert leg["departure_time"] <= leg["arrival_time"]
            if prev:
                assert leg["departure_time"] >= prev
            prev = leg["arrival_time"]


@pytest.mark.parametrize("flt", ["fastest", "cheapest"])
def test_filters_return_one(flt):
    r = search("Halte ITS", "Halte Tunjungan", "07:00", filter=flt)
    assert r["status"] == "ok" and len(r["routes"]) == 1


def test_free_passenger():
    r = search("Halte ITS", "Halte Tunjungan", "07:00", passenger_type="elderly")
    assert all(x["fare"] == 0 for x in r["routes"])


def test_ended_today():
    r = search("Halte ITS", "Halte Tunjungan", "23:30")
    assert r["status"] == "ended_today"
    assert r["message"] == "Sisa rute hari ini sudah habis, tunggu besok"
    assert r["routes"] == []


def test_api_endpoints():
    assert client.get("/health").json()["status"] == "ok"
    stops = client.get("/stops", params={"q": "its"}).json()
    assert stops and {"stop_id", "name", "group_id", "operators", "lat", "lon"} <= stops[0].keys()
    body = {"origin_stop_id": sid("Halte ITS"), "destination_stop_id": sid("Halte Tunjungan"),
            "departure_time": "07:00", "passenger_type": "general", "filter": "fastest"}
    res = client.post("/routes/search", json=body).json()
    assert res["status"] in ("ok", "ended_today")  # depends on today's day of week
    bad = client.post("/routes/search", json={**body, "departure_time": "7 pagi"}).json()
    assert bad["status"] == "error"
