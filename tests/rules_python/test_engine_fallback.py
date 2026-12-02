"""Same cases as tests/rules/ (Prolog), run on rules/engine_fallback.py (Python copy).

These run everywhere; tests/rules/ needs SWI-Prolog and PySwip.
"""
from rules import engine_fallback as e

STOP = {"stop_id": "X", "name": "X"}
CANDIDATE = {"legs": [
    {"route_id": "A", "operator": "Op", "direction": "x", "first_departure": "06:00", "last_departure": "20:00",
     "headway_min": 30, "board_stop": STOP, "alight_stop": STOP, "board_offset_min": 10, "alight_offset_min": 30,
     "walk_min_from_previous": 0, "distance_km": 5.0, "stops": []},
    {"route_id": "B", "operator": "Op", "direction": "y", "first_departure": "06:00", "last_departure": "20:00",
     "headway_min": 20, "board_stop": STOP, "alight_stop": STOP, "board_offset_min": 5, "alight_offset_min": 25,
     "walk_min_from_previous": 3, "distance_km": 4.0, "stops": []},
]}


def test_r1_r3_fare():
    assert e.trip_fare("general", [900]) == 5000
    assert e.trip_fare("student", [900]) == 2500
    assert e.trip_fare("elderly", [900]) == 0


def test_r2_transfer_window():
    assert e.trip_fare("general", [900, 1000]) == 5000
    assert e.trip_fare("general", [900, 1040]) == 10000


def test_r4_r5_r12_times():
    assert e.next_departure(360, 480, 30, 10, 0) == 370
    assert e.next_departure(360, 480, 30, 10, 420) == 430
    assert e.next_departure(360, 480, 30, 10, 491) is None
    assert e.transfer_wait(360, 480, 30, 10, 425) == (5, 430)


def test_r6_r7_status():
    assert e.search_status(0, 0) == ("no_route", "Tidak ada rute untuk tujuan tersebut")
    assert e.search_status(3, 0) == ("ended_today", "Sisa rute hari ini sudah habis, tunggu besok")
    assert e.search_status(3, 2) == ("ok", None)


def _r(i, d, t, f):
    return {"id": i, "duration_min": d, "transfers": t, "fare": f}


ROUTES = [_r("a", 60, 1, 2500), _r("b", 45, 2, 5000), _r("c", 45, 1, 5000), _r("d", 70, 0, 2500)]


def test_r9_r11_filters():
    assert e.filter_routes("fastest", ROUTES)[0]["id"] == "c"
    assert e.filter_routes("cheapest", ROUTES)[0]["id"] == "a"
    assert e.filter_routes("cheapest", [_r("a", 60, 1, 2500), _r("e", 60, 0, 2500)])[0]["id"] == "e"
    assert len(e.filter_routes("all", ROUTES)) == 4


def test_evaluate_one_transfer():
    r = e.evaluate([CANDIDATE], "07:00", "student", "all")
    assert r["status"] == "ok" and r["message"] is None
    route = r["routes"][0]
    assert (route["departure_time"], route["arrival_time"], route["duration_min"]) == ("07:10", "08:05", 55)
    assert (route["transfers"], route["fare"], route["distance_km"]) == (1, 2500, 9.0)


def test_evaluate_ended_today():
    r = e.evaluate([CANDIDATE], "21:00", "student", "all")
    assert r["status"] == "ended_today" and r["routes"] == []
