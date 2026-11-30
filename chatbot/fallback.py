"""Pattern-based extractor, used when the LLM is off or fails.

Turns a sentence such as "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar"
into {"asal": "Halte ITS", "tujuan": "Tunjungan", "jam": "15:00",
      "jenis_penumpang": "student", "filter": None, "maksud": "cari_rute"}.
Fields not mentioned stay None, so a follow-up like "kalau jam 5 sore?" only
changes the time of the previous search.
"""
from __future__ import annotations

import re

STOP_WORDS = (r"jam|pukul|pkl|sekitar|sekarang|nanti|besok|hari|pagi|siang|sore|malam|saya|aku|gue|gw|"
              r"yang|yg|ya|dong|deh|naik|untuk|buat|pakai|pake|tolong|bisa|tercepat|termurah|paling|"
              r"sebagai|status|sbg|pelajar|mahasiswa|mahasiswi|siswa|siswi|mhs|murid|lansia|umum|veteran|disabilitas|"
              r"difabel|berangkat|termurah|tercepet|hemat")
END = rf"(?=\s+(?:{STOP_WORDS})\b|\s+\d{{1,2}}[.:]\d{{2}}\b|\s*[,?!]|\.\s|\.$|$)"

PASSENGER = [
    ("student", r"\b(pelajar|mahasiswa|mahasiswi|siswa|siswi|murid|anak sekolah|kuliah|mhs)\b"),
    ("elderly", r"\b(lansia|lanjut usia|manula|kakek|nenek)\b"),
    ("disabled", r"\b(disabilitas|difabel|penyandang)\b"),
    ("veteran", r"\bveteran\b"),
    ("child", r"\b(balita|anak kecil|anak-anak|bayi)\b"),
    ("general", r"\b(umum|biasa|dewasa|pekerja|karyawan)\b"),
]
FILTERS = [
    ("fastest", r"\b(tercepat|paling cepat|paling cepet|tercepet|cepat aja|yang cepat|ngebut)\b"),
    ("cheapest", r"\b(termurah|paling murah|paling hemat|yang murah|hemat)\b"),
    ("all", r"\b(semua (rute|pilihan)|semua bus|semuanya|pilihan lain)\b"),
]
GREETING = r"^\s*(hai|halo|hallo|hello|hi|hey|pagi|siang|sore|malam|assalamualaikum|permisi|tes|test)\b[\s!.?]*$"
HELP = r"\b(cara pakai|bantuan|help|bisa apa|gimana caranya|bagaimana caranya)\b"


def _clean(name: str) -> str:
    name = re.sub(r"\s+", " ", name).strip(" ,.?!")
    name = re.sub(r"^(halte|terminal|stasiun)\s+(?=halte|terminal)", "", name, flags=re.I)
    return name


def parse_time(text: str):
    t = text.lower()
    if re.search(r"\bsekarang\b", t):
        return "now"
    m = (re.search(r"\b(?:jam|pukul|pkl\.?|sekitar)\s*(\d{1,2})(?:[.:](\d{2}))?(?:\s*(pagi|siang|sore|malam))?", t)
         or re.search(r"\b(\d{1,2})[.:](\d{2})(?:\s*(pagi|siang|sore|malam))?\b", t))
    if m:
        h, mi, part = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    else:
        m = re.search(r"\b(\d{1,2})\s*(pagi|siang|sore|malam)\b", t)
        if not m:
            return None
        h, mi, part = int(m.group(1)), 0, m.group(2)
    if part in ("sore", "malam") and h < 12:
        h += 12
    elif part == "siang" and h < 11:
        h += 12
    elif part == "pagi" and h == 12:
        h = 0
    if not (0 <= h <= 23 and 0 <= mi <= 59):
        return None
    return f"{h:02d}:{mi:02d}"


def extract(text: str) -> dict:
    out = {"asal": None, "tujuan": None, "jam": parse_time(text), "jenis_penumpang": None,
           "filter": None, "maksud": "cari_rute"}
    low = text.lower()
    for value, pat in PASSENGER:
        if re.search(pat, low):
            out["jenis_penumpang"] = value
            break
    for value, pat in FILTERS:
        if re.search(pat, low):
            out["filter"] = value
            break

    m = re.search(rf"\bdari\s+(.+?)\s+(?:ke|menuju|sampai|sampe|tujuan)\s+(.+?){END}", text, re.I)
    if m:
        out["asal"], out["tujuan"] = _clean(m.group(1)), _clean(m.group(2))
    else:
        m = re.search(rf"\b(?:ke|menuju|tujuan)\s+(.+?)\s+dari\s+(.+?){END}", text, re.I)
        if m:
            out["tujuan"], out["asal"] = _clean(m.group(1)), _clean(m.group(2))
        else:
            m = re.search(rf"\bdari\s+(.+?){END}", text, re.I)
            if m:
                out["asal"] = _clean(m.group(1))
            m = re.search(rf"(?:^|\b(?:mau|ingin|pengen|pingin|pergi|naik bus|ke arah)\s+)(?:ke|menuju)\s+(.+?){END}",
                          text, re.I) or re.search(rf"^\s*(?:ke|menuju)\s+(.+?){END}", text, re.I)
            if m:
                out["tujuan"] = _clean(m.group(1))
            if not out["asal"] and not out["tujuan"]:
                m = re.search(rf"^\s*([a-z0-9 &'\-]+?)\s+(?:ke|-|→|->)\s+(.+?){END}", text, re.I)
                if m:
                    out["asal"], out["tujuan"] = _clean(m.group(1)), _clean(m.group(2))

    has_search = any(out[k] for k in ("asal", "tujuan", "jam", "jenis_penumpang", "filter"))
    if not has_search:
        if re.search(GREETING, low):
            out["maksud"] = "sapaan"
        elif re.search(HELP, low):
            out["maksud"] = "bantuan"
        else:
            out["maksud"] = "lainnya"
    return out
