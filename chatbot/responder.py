"""Search result -> reply text.

template_reply() builds the reply from the result alone and is always correct.
grounded() checks a reply written by the LLM: every time, fare and route code in it
must appear in the result, otherwise the template reply is used instead.
"""
from __future__ import annotations

import re

FILTER_TITLE = {"fastest": "Rute tercepat", "cheapest": "Rute termurah"}


def hhmm(t: str) -> str:
    return t.replace(":", ".")


def rupiah(n: int) -> str:
    return "gratis" if not n else "Rp" + f"{n:,}".replace(",", ".")


def km(x: float) -> str:
    return f"{x:.1f}".replace(".", ",") + " km"


def steps(route: dict) -> list[str]:
    lines, n = [], 1
    for leg in route["legs"]:
        if leg.get("walk_before_min"):
            lines.append(f"{n}. Jalan kaki ±{leg['walk_before_min']} menit ke {leg['board_stop']['name']}.")
            n += 1
        lines.append(f"{n}. Naik {leg['route_id']} ({leg['operator']}) dari {leg['board_stop']['name']} "
                     f"pukul {hhmm(leg['departure_time'])}, turun di {leg['alight_stop']['name']} "
                     f"pukul {hhmm(leg['arrival_time'])}.")
        n += 1
    if route.get("walk_after_min"):
        lines.append(f"{n}. Jalan kaki ±{route['walk_after_min']} menit ke tujuan.")
    return lines


def summary(route: dict) -> str:
    pindah = "tanpa pindah bus" if not route["transfers"] else f"{route['transfers']}x pindah bus"
    return (f"Tiba {hhmm(route['arrival_time'])}, lama perjalanan {route['duration_min']} menit, "
            f"{pindah}, tarif {rupiah(route['fare'])}, jarak {km(route['distance_km'])}.")


def alternative_line(alt) -> str:
    if not alt:
        return "Halte alternatif: tidak ada."
    side = "tujuanmu" if alt.get("replaces") == "destination" else "halte asalmu"
    return (f"Halte alternatif terdekat: {alt['name']} (±{alt['distance_m']} m dari {side}), "
            f"dari sana masih ada bus.")


def template_reply(origin: str, destination: str, search: dict, result: dict) -> str:
    status = result["status"]
    if status == "error":
        return f"Maaf, pencariannya gagal: {result['message']}"
    if status != "ok":
        return f"{result['message']}.\n{alternative_line(result.get('alternative_stop'))}"
    routes = result["routes"]
    first = routes[0]
    title = FILTER_TITLE.get(search.get("filter"))
    if title:
        head = f"{title} dari {origin} ke {destination}:"
    elif len(routes) == 1:
        head = f"Ada 1 bus yang masih tersedia dari {origin} ke {destination}:"
    else:
        head = f"Ada {len(routes)} pilihan bus yang masih tersedia dari {origin} ke {destination}. Yang paling awal:"
    lines = [head, *steps(first), summary(first)]
    if len(routes) > 1:
        lines.append("Pilihan lain:")
        for r in routes[1:4]:
            via = " → ".join(l["route_id"] for l in r["legs"])
            lines.append(f"• {hhmm(r['departure_time'])}–{hhmm(r['arrival_time'])} naik {via}, {rupiah(r['fare'])}")
    return "\n".join(lines)


def facts_for_llm(origin: str, destination: str, search: dict, result: dict) -> dict:
    """The only data the LLM may use when writing a reply."""
    return {
        "asal": origin, "tujuan": destination, "filter": search.get("filter"),
        "status": result["status"], "pesan": result.get("message"),
        "halte_alternatif": result.get("alternative_stop") and {
            "nama": result["alternative_stop"]["name"], "jarak_m": result["alternative_stop"]["distance_m"],
            "dekat": "tujuan" if result["alternative_stop"].get("replaces") == "destination" else "asal"},
        "rute": [{
            "berangkat": r["departure_time"], "tiba": r["arrival_time"], "durasi_menit": r["duration_min"],
            "pindah": r["transfers"], "tarif": r["fare"], "jarak_km": r["distance_km"],
            "jalan_kaki_akhir_menit": r.get("walk_after_min", 0),
            "langkah": [{"rute": l["route_id"], "operator": l["operator"], "naik_di": l["board_stop"]["name"],
                         "jam_naik": l["departure_time"], "turun_di": l["alight_stop"]["name"],
                         "jam_turun": l["arrival_time"], "jalan_kaki_sebelum_menit": l.get("walk_before_min", 0)}
                        for l in r["legs"]],
        } for r in result["routes"][:4]],
    }


def grounded(reply: str, result: dict) -> bool:
    times, fares, codes = set(), {0}, set()
    for r in result["routes"]:
        times |= {r["departure_time"], r["arrival_time"]}
        fares.add(r["fare"])
        for l in r["legs"]:
            times |= {l["departure_time"], l["arrival_time"]}
            codes.add(l["route_id"].upper())
    for h, m in re.findall(r"\b(\d{1,2})[.:](\d{2})\b", reply):
        if f"{int(h):02d}:{m}" not in times:
            return False
    for amount in re.findall(r"Rp\s?([\d.]+)", reply):
        if int(amount.replace(".", "") or 0) not in fares:
            return False
    for code in re.findall(r"\b(FD\d{1,2}|R\d|SBT)\b", reply.upper()):
        if code not in codes:
            return False
    if result["status"] != "ok" and result.get("message") and result["message"].lower() not in reply.lower():
        return False
    return True
