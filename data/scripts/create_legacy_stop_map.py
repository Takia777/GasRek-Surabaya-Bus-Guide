import csv, json, collections, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKUP = ROOT.parent / "GasRek-backup-task02"
RAW = ROOT / "data/raw/moovit/moovit_lines.json"
OUT = ROOT / "data/raw/legacy_stop_id_map.csv"

read = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
stops = read(BACKUP / "stops.csv")
groups = read(BACKUP / "stop_groups.csv")
source = json.loads(RAW.read_text(encoding="utf-8"))["lines"]

group_by_stop = {}
for g in groups:
    for sid in g["stop_ids"].split(";"):
        group_by_stop[sid] = g["group_id"]

raw_names = collections.defaultdict(collections.Counter)
for line in source:
    for sid, name, lat, lon in line["stops"]:
        raw_names[str(sid)][name] += 1

rows = []
seen = set()

for stop in stops:
    sid, legacy_name = stop["stop_id"], stop["name"]
    group_id = group_by_stop.get(sid)
    if not group_id:
        raise ValueError(f"Legacy group missing: {sid}")

    for raw_id in stop["moovit_stop_ids"].split(";"):
        raw_id = raw_id.strip()
        if not raw_id or raw_id in seen:
            raise ValueError(f"Duplicate or empty raw ID: {raw_id}")
        if raw_id not in raw_names:
            raise ValueError(f"Raw ID missing from source: {raw_id}")

        raw_name = raw_names[raw_id].most_common(1)[0][0]
        raw_name = re.sub(r"\bTeminal\b", "Terminal", raw_name, flags=re.I)
        rows.append([raw_id, sid, legacy_name, raw_name, group_id])
        seen.add(raw_id)

if len({r[1] for r in rows}) != 832 or len(rows) != 886:
    raise ValueError("Legacy mapping counts do not match expected baseline.")

with OUT.open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["moovit_stop_id", "legacy_stop_id", "legacy_name", "raw_name", "legacy_group_id"])
    w.writerows(sorted(rows))

print("Raw IDs:", len(rows))
print("Legacy Stops:", len({r[1] for r in rows}))
print("Legacy Groups:", len(set(r[4] for r in rows)))
print("Mapping saved:", OUT)
