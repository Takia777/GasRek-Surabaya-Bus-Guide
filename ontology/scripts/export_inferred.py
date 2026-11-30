from __future__ import annotations

import csv
import os
import sys
from pathlib import Path
from typing import Any

from owlready2 import get_ontology, sync_reasoner


SCRIPT_DIR = Path(__file__).resolve().parent
ONTOLOGY_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = ONTOLOGY_DIR.parent
ONTOLOGY_FILE = ONTOLOGY_DIR / "gasrek.owl"
OUTPUT_DIR = ONTOLOGY_DIR / "inferred"

EXPECTED_TRANSFER_STOPS = 158  # Expected from the current project dataset snapshot.


def values_of(prop: Any, subject: Any) -> list[Any]:
    """Return property values as a list for both functional and non-functional properties."""
    if prop is None:
        return []
    try:
        value = prop[subject]
    except Exception:
        return []
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return [value]


def first_value(prop: Any, subject: Any, default: str = "") -> Any:
    vals = values_of(prop, subject)
    return vals[0] if vals else default


def entity_id(entity: Any) -> str:
    return getattr(entity, "name", "") if entity is not None else ""


def display_name(name_prop: Any, entity: Any) -> str:
    value = first_value(name_prop, entity, "")
    return str(value) if value != "" else entity_id(entity)


def scalar_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def join_ids(entities: set[Any] | list[Any]) -> str:
    return "|".join(sorted(entity_id(x) for x in entities if x is not None))


def join_names(name_prop: Any, entities: set[Any] | list[Any]) -> str:
    ordered = sorted((x for x in entities if x is not None), key=entity_id)
    return "|".join(display_name(name_prop, x) for x in ordered)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    if not ONTOLOGY_FILE.exists():
        print(f"[ERROR] File ontology tidak ditemukan: {ONTOLOGY_FILE}")
        print("Jalankan script dari repository GasRek; jangan pindahkan folder ontology.")
        return 1

    print("[1/5] Memuat ontology GasRek...")
    # On Windows, avoid letting Owlready2 open a file:// URI as /C:/... .
    # Pass an open binary file instead, matching the working populate.py pattern.
    with ONTOLOGY_FILE.open("rb") as ontology_file:
        onto = get_ontology(ONTOLOGY_FILE.resolve().as_uri()).load(fileobj=ontology_file)

    required_classes = ["Operator", "Route", "Stop", "StopGroup", "Area", "Fare", "PassengerType", "TransferStop"]
    required_properties = [
        "servesStop", "isServedBy", "partOfGroup", "hasStop", "locatedIn",
        "operatedBy", "hasFare", "forPassengerType", "name", "latitude", "longitude",
    ]

    missing = [name for name in required_classes + required_properties if getattr(onto, name, None) is None]
    if missing:
        print("[ERROR] Ada class/property yang belum ditemukan di gasrek.owl:")
        for name in missing:
            print(f"  - {name}")
        print("Periksa apakah ontology yang dibuka adalah versi terbaru.")
        return 1

    # Bracket access avoids any Python attribute-name ambiguity (the OWL
    # data property is literally named "name").
    name_prop = onto["name"]
    latitude_prop = onto["latitude"]
    longitude_prop = onto["longitude"]

    print("[2/5] Menjalankan HermiT reasoner...")
    print("      Proses ini dapat memerlukan waktu dan Java Runtime Environment.")
    try:
        # Put inferred class/property assertions in the GasRek ontology context.
        # This makes the inferred TransferStop instances queryable below.
        with onto:
            sync_reasoner([onto], infer_property_values=True, debug=1)
    except Exception as exc:
        print("\n[ERROR] HermiT gagal dijalankan melalui Owlready2.")
        print(f"Detail: {exc}")
        print("Pastikan Java terinstal dan dapat ditemukan oleh Python.")
        print("Jika Java tidak terdeteksi, atur JAVA_EXE di environment atau script.")
        return 1

    try:
        inconsistent = list(onto.world.inconsistent_classes())
    except Exception:
        inconsistent = []
    if inconsistent:
        print("[ERROR] Ontology memiliki class yang tidak konsisten:")
        for cls in inconsistent:
            print(f"  - {cls}")
        print("Export dihentikan agar hasil tidak menyesatkan.")
        return 1

    print("[3/5] Mengambil individual hasil klasifikasi TransferStop...")
    transfer_class = onto.TransferStop
    transfer_stops = sorted(list(transfer_class.instances()), key=entity_id)
    print(f"      TransferStop hasil reasoner: {len(transfer_stops)}")

    # Build Route -> Stop and Stop -> Route maps from asserted servesStop links.
    # This avoids relying on inverse-property triples being physically stored.
    routes = list(onto.Route.instances())
    stops = list(onto.Stop.instances())
    stop_groups = list(onto.StopGroup.instances())

    stop_to_routes: dict[Any, set[Any]] = {}
    for route in routes:
        for stop in values_of(onto.servesStop, route):
            stop_to_routes.setdefault(stop, set()).add(route)

    stop_to_groups: dict[Any, set[Any]] = {}
    group_to_stops: dict[Any, set[Any]] = {}
    for stop in stops:
        for group in values_of(onto.partOfGroup, stop):
            stop_to_groups.setdefault(stop, set()).add(group)
            group_to_stops.setdefault(group, set()).add(stop)

    group_to_routes: dict[Any, set[Any]] = {}
    for group, members in group_to_stops.items():
        group_routes: set[Any] = set()
        for stop in members:
            group_routes.update(stop_to_routes.get(stop, set()))
        group_to_routes[group] = group_routes

    # Export only the individual class memberships returned by HermiT.
    transfer_rows: list[dict[str, Any]] = []
    for stop in transfer_stops:
        groups = stop_to_groups.get(stop, set())
        areas = values_of(onto.locatedIn, stop)
        routes_for_stop = stop_to_routes.get(stop, set())
        group = sorted(groups, key=entity_id)[0] if groups else None
        area = sorted(areas, key=entity_id)[0] if areas else None
        transfer_rows.append({
            "stop_id": entity_id(stop),
            "stop_name": display_name(name_prop, stop),
            "stop_group_id": entity_id(group) if group else "",
            "stop_group_name": display_name(name_prop, group) if group else "",
            "area_id": entity_id(area) if area else "",
            "area_name": display_name(name_prop, area) if area else "",
            "latitude": scalar_text(first_value(latitude_prop, stop, "")),
            "longitude": scalar_text(first_value(longitude_prop, stop, "")),
            "route_count": len(routes_for_stop),
            "route_ids": join_ids(routes_for_stop),
            "route_names": join_names(name_prop, routes_for_stop),
        })

    print("[4/5] Menyusun data StopGroup untuk integrasi graph...")
    group_rows: list[dict[str, Any]] = []
    for group in sorted(stop_groups, key=entity_id):
        members = sorted(group_to_stops.get(group, set()), key=entity_id)
        routes_for_group = group_to_routes.get(group, set())
        for stop in members:
            stop_routes = stop_to_routes.get(stop, set())
            group_rows.append({
                "stop_group_id": entity_id(group),
                "stop_group_name": display_name(name_prop, group),
                "stop_id": entity_id(stop),
                "stop_name": display_name(name_prop, stop),
                "latitude": scalar_text(first_value(latitude_prop, stop, "")),
                "longitude": scalar_text(first_value(longitude_prop, stop, "")),
                "stop_route_count": len(stop_routes),
                "stop_route_ids": join_ids(stop_routes),
                "stop_route_names": join_names(name_prop, stop_routes),
                "group_route_count": len(routes_for_group),
                "group_route_ids": join_ids(routes_for_group),
                "group_route_names": join_names(name_prop, routes_for_group),
                "is_multi_route_group": "yes" if len(routes_for_group) >= 2 else "no",
            })

    print("[5/5] Menulis file CSV...")
    transfer_fields = [
        "stop_id", "stop_name", "stop_group_id", "stop_group_name",
        "area_id", "area_name", "latitude", "longitude",
        "route_count", "route_ids", "route_names",
    ]
    group_fields = [
        "stop_group_id", "stop_group_name", "stop_id", "stop_name",
        "latitude", "longitude", "stop_route_count", "stop_route_ids",
        "stop_route_names", "group_route_count", "group_route_ids",
        "group_route_names", "is_multi_route_group",
    ]

    transfer_path = OUTPUT_DIR / "transfer_stops.csv"
    groups_path = OUTPUT_DIR / "stop_groups.csv"
    write_csv(transfer_path, transfer_fields, transfer_rows)
    write_csv(groups_path, group_fields, group_rows)

    multi_route_groups = sum(1 for group in stop_groups if len(group_to_routes.get(group, set())) >= 2)

    print("\n" + "=" * 48)
    print("GASREK INFERENCE EXPORT COMPLETE")
    print("=" * 48)
    print(f"TransferStop inferred by HermiT : {len(transfer_rows)}")
    print(f"StopGroup exported              : {len(stop_groups)}")
    print(f"Stop-to-StopGroup rows           : {len(group_rows)}")
    print(f"Multi-route StopGroup candidates : {multi_route_groups}")
    print(f"\nSaved: {transfer_path}")
    print(f"Saved: {groups_path}")

    if len(transfer_rows) != EXPECTED_TRANSFER_STOPS:
        print("\n[WARNING] Jumlah TransferStop berbeda dari target snapshot dataset.")
        print(f"Target acuan: {EXPECTED_TRANSFER_STOPS}; hasil aktual: {len(transfer_rows)}.")
        print("Jangan mengubah data secara manual; periksa definisi ontology dan reasoner.")
    else:
        print("\n[OK] Jumlah TransferStop sesuai target snapshot dataset (158).")

    print("\nCatatan: stop_groups.csv adalah ekspor relasi kelompok halte dan agregasi rute,")
    print("bukan hasil inferensi class TransferStopGroup (class tersebut tidak digunakan).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
