import csv
import re
import sys
import traceback
from pathlib import Path

from owlready2 import AllDifferent, get_ontology


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
ONTO_FILE = ROOT / "ontology" / "gasrek.owl"

REQUIRED_CLASSES = ["Operator", "Route", "Stop", "StopGroup", "TransferStop", "Area", "Fare", "PassengerType",]
REQUIRED_OBJECT_PROPERTIES = ["operatedBy", "servesStop", "isServedBy", "partOfGroup", "locatedIn", "hasFare", "forPassengerType", "hasStop",]
REQUIRED_DATA_PROPERTIES = ["name", "latitude", "longitude", "firstDeparture", "lastDeparture", "headwayMinutes", "fareAmount",]


def read_csv(filename):
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"CSV tidak ditemukan: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def clean(value):
    return "" if value is None else str(value).strip()


def safe_name(value):
    value = clean(value)
    value = re.sub(r"[^A-Za-z0-9_]", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    if not value:
        value = "unnamed"
    if value[0].isdigit():
        value = "_" + value
    return value


def to_number(value):
    value = clean(value)
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def replace_data_value(individual, prop, value):
    """Replace an existing data-property value instead of appending it."""
    if value is None or value == "":
        return

    attribute = prop.python_name
    current = getattr(individual, attribute, None)
    if isinstance(current, list):
        current.clear()
        current.append(value)
    else:
        setattr(individual, attribute, value)


def set_data_value(individual, prop, value):
    """Assign a data-property value using its Python attribute safely.

    In Owlready2, non-functional properties are exposed as lists, while
    functional properties are exposed as scalar values. The ontology's
    data property is named ``name``, which collides with Thing.name (the
    individual's IRI fragment). In main(), that property is therefore given
    the Python alias ``display_name`` before this helper is used.
    """
    if value is None or value == "":
        return

    attribute = prop.python_name
    current = getattr(individual, attribute, None)

    if isinstance(current, list):
        if value not in current:
            current.append(value)
        return

    if current is None:
        setattr(individual, attribute, value)
        return

    if current != value:
        raise ValueError(
            f"Data property '{prop.name}' pada individual '{individual.name}' "
            f"sudah memiliki nilai '{current}', tidak dapat ditimpa dengan '{value}'."
        )


def first_value(row, candidates):
    normalized = {clean(k).lower(): v for k, v in row.items()}
    for candidate in candidates:
        value = clean(normalized.get(candidate.lower(), ""))
        if value:
            return value
    return ""


def require_entities(onto):
    missing = []
    for name in REQUIRED_CLASSES + REQUIRED_OBJECT_PROPERTIES + REQUIRED_DATA_PROPERTIES:
        if onto[name] is None:
            missing.append(name)
    if missing:
        raise ValueError(
            "Schema gasrek.owl belum lengkap. Entitas berikut belum ditemukan: "
            + ", ".join(missing)
            + ". Periksa nama class/property di Protégé, simpan, lalu jalankan ulang."
        )


def require_domain_range(prop, domain, range_):
    domains = {getattr(x, "name", str(x)) for x in prop.domain}
    ranges = {getattr(x, "name", str(x)) for x in prop.range}
    if domain not in domains or range_ not in ranges:
        raise ValueError(
            f"Domain/range {prop.name} belum sesuai. "
            f"Diharapkan Domain={domain}, Range={range_}; "
            f"terbaca Domain={sorted(domains)}, Range={sorted(ranges)}."
        )


def main():
    if not ONTO_FILE.exists():
        raise FileNotFoundError(f"File ontology tidak ditemukan: {ONTO_FILE}")

    # Load the schema created and saved in Protégé.
    with ONTO_FILE.open("rb") as ontology_file:
        onto = get_ontology(ONTO_FILE.as_uri()).load(fileobj=ontology_file)

    require_entities(onto)

    # Get classes.
    Operator = onto["Operator"]
    Route = onto["Route"]
    Stop = onto["Stop"]
    StopGroup = onto["StopGroup"]
    Area = onto["Area"]
    Fare = onto["Fare"]
    PassengerType = onto["PassengerType"]

    # Get object properties.
    operatedBy = onto["operatedBy"]
    servesStop = onto["servesStop"]
    isServedBy = onto["isServedBy"]
    partOfGroup = onto["partOfGroup"]
    locatedIn = onto["locatedIn"]
    hasFare = onto["hasFare"]
    forPassengerType = onto["forPassengerType"]
    hasStop = onto["hasStop"]

    # Get data properties.
    name_prop = onto["name"]
    # Avoid collision with Owlready2's built-in Individual.name attribute.
    # The OWL property IRI remains #name; only its Python-side alias changes.
    name_prop.python_name = "display_name"
    latitude = onto["latitude"]
    longitude = onto["longitude"]
    firstDeparture = onto["firstDeparture"]
    lastDeparture = onto["lastDeparture"]
    headwayMinutes = onto["headwayMinutes"]
    fareAmount = onto["fareAmount"]

    # Catch common schema mistakes before creating hundreds of individuals.
    require_domain_range(operatedBy, "Route", "Operator")
    require_domain_range(hasFare, "Operator", "Fare")
    require_domain_range(forPassengerType, "Fare", "PassengerType")
    require_domain_range(servesStop, "Route", "Stop")
    require_domain_range(isServedBy, "Stop", "Route")
    require_domain_range(partOfGroup, "Stop", "StopGroup")
    require_domain_range(hasStop, "StopGroup", "Stop")
    require_domain_range(locatedIn, "Stop", "Area")

    operators_data = read_csv("operators.csv")
    routes_data = read_csv("routes.csv")
    stops_data = read_csv("stops.csv")
    groups_data = read_csv("stop_groups.csv")
    route_stops_data = read_csv("route_stops.csv")
    fares_data = read_csv("fares.csv")

    # Ensure the source data has the columns used below.
    required_columns = {
        "operators.csv": (operators_data, {"operator_id", "name"}),
        "routes.csv": (routes_data, {"route_id", "operator_id", "name"}),
        "stops.csv": (stops_data, {"stop_id", "name", "group_id", "lat", "lon", "area"}),
        "stop_groups.csv": (groups_data, {"group_id", "name"}),
        "route_stops.csv": (route_stops_data, {"route_id", "stop_id"}),
        "fares.csv": (fares_data, {"operator_id", "passenger_type", "label", "amount"}),
    }
    for filename, (rows, expected) in required_columns.items():
        actual = set(rows[0].keys()) if rows else set()
        missing = expected - actual
        if missing:
            raise ValueError(f"Kolom {sorted(missing)} tidak ditemukan di {filename}")

    operator_map = {}
    route_map = {}
    stop_map = {}
    group_map = {}
    area_map = {}
    passenger_map = {}
    fare_map = {}

    with onto:
        # 1. Operators
        print("[1/7] Membuat individual Operator...")
        for row in operators_data:
            operator_id = clean(row.get("operator_id"))
            if not operator_id:
                continue
            individual = Operator(safe_name(operator_id))
            display_name = clean(row.get("name"))
            if display_name:
                set_data_value(individual, name_prop, display_name)
            operator_map[operator_id] = individual

        # 2. Stop groups
        print("[2/7] Membuat individual StopGroup...")
        for row in groups_data:
            group_id = clean(row.get("group_id"))
            if not group_id:
                continue
            individual = StopGroup(safe_name(group_id))
            group_name = clean(row.get("name")) or group_id
            set_data_value(individual, name_prop, group_name)
            group_map[group_id] = individual

        # 3. Areas (derived from the area column in stops.csv)
        print("[3/7] Membuat individual Area...")
        area_names = sorted({clean(row.get("area")) for row in stops_data if clean(row.get("area"))})
        for area_name in area_names:
            individual = Area(safe_name("AREA_" + area_name))
            set_data_value(individual, name_prop, area_name)
            area_map[area_name] = individual

        # 4. Stops and their group/area relationships
        print("[4/7] Membuat individual Stop dan relasinya...")
        for row in stops_data:
            stop_id = clean(row.get("stop_id"))
            if not stop_id:
                continue
            individual = Stop(safe_name(stop_id))
            stop_name = clean(row.get("name"))
            if stop_name:
                replace_data_value(individual, name_prop, stop_name)

            lat = to_number(row.get("lat"))
            lon = to_number(row.get("lon"))
            if lat is not None:
                set_data_value(individual, latitude, lat)
            if lon is not None:
                set_data_value(individual, longitude, lon)

            group_id = clean(row.get("group_id"))
            group = group_map.get(group_id)
            if group is not None:
                if group not in individual.partOfGroup:
                    individual.partOfGroup.append(group)
                # Assert the inverse relation too, so the group membership is
                # directly visible even before a reasoner is run.
                if individual not in group.hasStop:
                    group.hasStop.append(individual)

            area_name = clean(row.get("area"))
            area = area_map.get(area_name)
            if area is not None and area not in individual.locatedIn:
                individual.locatedIn.append(area)

            stop_map[stop_id] = individual

        # 5. Routes and their operator relationships
        print("[5/7] Membuat individual Route...")
        for row in routes_data:
            route_id = clean(row.get("route_id"))
            if not route_id:
                continue
            individual = Route(safe_name(route_id))
            route_name = clean(row.get("name"))
            if route_name:
                set_data_value(individual, name_prop, route_name)

            operator = operator_map.get(clean(row.get("operator_id")))
            if operator is not None:
                individual.operatedBy.append(operator)

            first = clean(row.get("first_departure"))
            last = clean(row.get("last_departure"))
            headway = to_number(row.get("headway_min"))
            if first:
                set_data_value(individual, firstDeparture, first)
            if last:
                set_data_value(individual, lastDeparture, last)
            if headway is not None:
                set_data_value(individual, headwayMinutes, headway)

            route_map[route_id] = individual

        # 6. Route-stop relationships from route_stops.csv
        print("[6/7] Menghubungkan Route dengan Stop...")
        route_stop_pairs = set()
        for row in route_stops_data:
            route_id = clean(row.get("route_id"))
            stop_id = clean(row.get("stop_id"))
            route = route_map.get(route_id)
            stop = stop_map.get(stop_id)
            if route is None or stop is None:
                continue
            pair = (route_id, stop_id)
            if pair in route_stop_pairs:
                continue
            route_stop_pairs.add(pair)
            if stop not in route.servesStop:
                route.servesStop.append(stop)
            if route not in stop.isServedBy:
                stop.isServedBy.append(route)

        # 7. Passenger types and fares
        print("[7/7] Membuat individual PassengerType dan Fare...")
        passenger_labels = {}
        for row in fares_data:
            passenger_type = clean(row.get("passenger_type"))
            label = clean(row.get("label"))
            if passenger_type and passenger_type not in passenger_labels and label:
                passenger_labels[passenger_type] = label

        for passenger_type, label in passenger_labels.items():
            individual = PassengerType(safe_name("PASSENGER_" + passenger_type))
            set_data_value(individual, name_prop, label)
            passenger_map[passenger_type] = individual

        for row in fares_data:
            operator_id = clean(row.get("operator_id"))
            passenger_type = clean(row.get("passenger_type"))
            if not operator_id or not passenger_type:
                continue

            fare_id = safe_name(f"FARE_{operator_id}_{passenger_type}")
            individual = Fare(fare_id)
            fare_label = clean(row.get("label")) or passenger_type
            operator_name = clean(row.get("operator_id"))
            set_data_value(individual, name_prop, f"{operator_name} - {fare_label}")

            amount = to_number(row.get("amount"))
            if amount is not None:
                set_data_value(individual, fareAmount, amount)

            operator = operator_map.get(operator_id)
            passenger = passenger_map.get(passenger_type)
            if operator is not None and individual not in operator.hasFare:
                operator.hasFare.append(individual)
            if passenger is not None and passenger not in individual.forPassengerType:
                individual.forPassengerType.append(passenger)

            fare_map[fare_id] = individual

    # Declare route individuals pairwise different for the min 2 Route
    # cardinality restriction used by TransferStop.
    route_individuals = list(route_map.values())
    if route_individuals:
        with onto:
            AllDifferent(route_individuals)

    # Save populated knowledge base back to gasrek.owl.
    temp_onto_file = ONTO_FILE.with_name("gasrek_populated.tmp.owl")
    onto.save(file=str(temp_onto_file), format="rdfxml")
    temp_onto_file.replace(ONTO_FILE)

    print("\n========================================")
    print("GASREK CSV-TO-OWL POPULATION COMPLETE")
    print("========================================")
    print(f"Operators              : {len(operator_map)}")
    print(f"Routes                 : {len(route_map)}")
    print(f"Stops                  : {len(stop_map)}")
    print(f"StopGroups             : {len(group_map)}")
    print(f"Areas                  : {len(area_map)}")
    print(f"PassengerTypes         : {len(passenger_map)}")
    print(f"Fares                  : {len(fare_map)}")
    print(f"Unique route-stop links: {len(route_stop_pairs)}")
    print(f"Ontology saved         : {ONTO_FILE}")
    print("\nBerikutnya: buka gasrek.owl di Protégé dan jalankan HermiT.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n[ERROR] {exc}")
        traceback.print_exc()
        sys.exit(1)
