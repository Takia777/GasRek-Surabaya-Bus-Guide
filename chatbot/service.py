"""Chatbot flow for POST /chat.

message -> fields (Gemini, or the pattern fallback) -> merge with the session's
previous search -> resolve stop names (ask back when ambiguous) -> run the same
search as the form -> reply (Gemini text only if it passes the grounding check,
otherwise the template).
"""
from __future__ import annotations

import os
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from backend.app.graph_client import search_stops_scored
from backend.app.search import SearchError, run_search

from . import fallback, responder
from .extractor import Gemini, LLMError

SESSION_TTL_S = 2 * 60 * 60
PLACE_PREFIXES = ("halte", "terminal", "stasiun", "shelter", "bundaran")
HELP_TEXT = ("Tulis asal, tujuan, dan jam berangkat, misalnya: "
             "\"Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar\". "
             "Tambahkan \"tercepat\" atau \"termurah\" kalau mau satu pilihan terbaik.")
GREETING_TEXT = "Halo! Aku GasRek!, bantu cari bus kota Surabaya. " + HELP_TEXT
OTHER_TEXT = "Aku hanya bisa membantu mencari rute bus di Surabaya. " + HELP_TEXT
PASSENGER_LABEL = {"general": "umum", "student": "pelajar/mahasiswa", "elderly": "lansia", "child": "anak",
                   "disabled": "penyandang disabilitas", "veteran": "veteran"}


def _norm(text):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).split())


class ChatService:
    def __init__(self, net, graph, llm: Gemini | None = None, timezone="Asia/Jakarta"):
        self.net, self.graph = net, graph
        self.llm = llm if llm is not None else Gemini()
        self.use_fallback_only = os.getenv("CHATBOT_USE_FALLBACK", "false").lower() == "true"
        self.tz = ZoneInfo(timezone)
        self.sessions: dict[str, dict] = {}

    # ------------------------------------------------------------ status
    @property
    def mode(self) -> str:
        return "gemini" if self.llm.enabled and not self.use_fallback_only else "fallback"

    def llm_ok(self) -> bool:
        return self.mode == "gemini" and self.llm.last_ok is not False

    # ------------------------------------------------------- stop names
    def resolve(self, text: str):
        """Returns ("ok", stop_id) | ("ambiguous", [stop ids]) | ("not_found", None)."""
        if text in self.net.stops:
            return "ok", text
        q = _norm(text)
        hits = search_stops_scored(self.net, text, 40)
        if not hits:
            return "not_found", None
        best_per_group = {}
        for score, sid in hits:
            g = self.net.stops[sid]["group_id"]
            name = _norm(self.net.stops[sid]["name"])
            rank = (score, name == q, -len(name))
            if g not in best_per_group or rank > best_per_group[g][0]:
                best_per_group[g] = (rank, sid)
        groups = sorted(best_per_group.values(), reverse=True)
        if len(groups) == 1:
            return "ok", groups[0][1]
        names = {sid: _norm(self.net.stops[sid]["name"]) for _, sid in groups}
        exact = [sid for sid, n in names.items() if n == q]
        # an exact full name wins; a single word like "Manyar" that starts other names is asked back
        if exact and (len(q.split()) > 1 or not any(n.startswith(q + " ") for sid, n in names.items()
                                                       if sid not in exact)):
            return "ok", exact[0]
        prefixed = [sid for sid, n in names.items() if any(n == f"{p} {q}" for p in PLACE_PREFIXES)]
        if len(prefixed) == 1 and not exact:
            return "ok", prefixed[0]
        top = groups[0][0][0]
        if top < 1.8:  # only typo matches: offer them
            return "ambiguous", [sid for _, sid in groups[:5]]
        strong = [sid for rank, sid in groups if rank[0] >= 1.8]
        if len(strong) == 1:
            return "ok", strong[0]
        return "ambiguous", strong[:5]

    def _option(self, sid):
        s = self.net.stops[sid]
        return {"stop_id": sid, "name": s["name"], "area": s["area"], "routes": s["route_list"]}

    def _pick(self, message: str, options: list[str]):
        """Answer to an 'ambiguous' question: number, stop id, or name."""
        m = message.strip()
        if re.fullmatch(r"\d{1,2}", m) and 1 <= int(m) <= len(options):
            return options[int(m) - 1]
        if m in options:
            return m
        q = _norm(m)
        for sid in options:
            if _norm(self.net.stops[sid]["name"]) == q:
                return sid
        return None

    # -------------------------------------------------------------- main
    def handle(self, session_id: str, message: str, today=None) -> dict:
        now = time.time()
        self.sessions = {k: v for k, v in self.sessions.items() if now - v["ts"] < SESSION_TTL_S}
        st = self.sessions.setdefault(session_id, {"fields": {}, "stops": {}, "pending": None,
                                                   "awaiting": None, "ts": now})
        st["ts"] = now

        if st["pending"]:  # the user is answering "which stop?"
            sid = self._pick(message, st["pending"]["options"])
            if sid:
                st["stops"][st["pending"]["field"]] = sid
                st["pending"] = None
                return self._search(st, today)
            st["pending"] = None  # a new question instead; read it normally

        fields = self._extract(message, st["fields"])
        intent = fields.pop("maksud", "cari_rute")
        new = {k: v for k, v in fields.items() if v}
        awaiting, st["awaiting"] = st["awaiting"], None
        if awaiting and not new.get("asal") and not new.get("tujuan"):
            # the user answers "dari halte mana?" with just a name
            name = re.split(r"\s+(?:jam|pukul|sekarang)\b", message.strip(" .?!"), maxsplit=1, flags=re.I)[0]
            new[awaiting], intent = re.sub(r"^(dari|ke|menuju)\s+", "", name, flags=re.I), "cari_rute"
        if intent != "cari_rute" and not new:
            text = {"sapaan": GREETING_TEXT, "bantuan": HELP_TEXT}.get(intent, OTHER_TEXT)
            return self._reply(text)
        for key in ("asal", "tujuan"):
            if new.get(key):
                st["stops"].pop(key, None)
        st["fields"].update(new)
        return self._search(st, today)

    def _extract(self, message, previous):
        if self.mode == "gemini":
            try:
                return self.llm.extract(message, previous)
            except LLMError:
                pass
        return fallback.extract(message)

    def _search(self, st, today):
        f = st["fields"]
        for key, ask in (("asal", "Mau berangkat dari halte mana?"), ("tujuan", "Mau ke halte mana?")):
            if key in st["stops"]:
                continue
            if not f.get(key):
                st["awaiting"] = key
                return self._reply(ask)
            status, value = self.resolve(f[key])
            if status == "not_found":
                name = f.pop(key)
                label = "asal" if key == "asal" else "tujuan"
                return self._reply(f"Aku tidak menemukan halte \"{name}\" untuk {label}. Coba tulis nama halte "
                                   "terdekatnya, misalnya Halte ITS atau Terminal Purabaya.")
            if status == "ambiguous":
                st["pending"] = {"field": key, "options": value}
                label = "asal" if key == "asal" else "tujuan"
                lines = [f"Ada beberapa halte yang cocok dengan \"{f[key]}\" untuk {label}. Maksudnya yang mana?"]
                lines += [f"{i}. {self.net.stops[s]['name']} ({self.net.stops[s]['area']})"
                          for i, s in enumerate(value, 1)]
                lines.append("Balas dengan nomor atau nama halte.")
                return self._reply("\n".join(lines), needs_clarification=True,
                                   options=[self._option(s) for s in value])
            st["stops"][key] = value

        jam = f.get("jam") or "now"
        if jam == "now":
            jam = datetime.now(self.tz).strftime("%H:%M")
        search = {"origin_stop_id": st["stops"]["asal"], "destination_stop_id": st["stops"]["tujuan"],
                  "departure_time": jam, "passenger_type": f.get("jenis_penumpang") or "general",
                  "filter": f.get("filter") or "all"}
        try:
            result = run_search(self.net, self.graph, search, today)
        except SearchError as e:
            result = {"status": "error", "message": str(e), "routes": [], "alternative_stop": None}
        origin = self.net.stops[search["origin_stop_id"]]["name"]
        destination = self.net.stops[search["destination_stop_id"]]["name"]
        text = responder.template_reply(origin, destination, search, result)
        if self.mode == "gemini" and result["status"] != "error":
            try:
                llm_text = self.llm.respond(responder.facts_for_llm(origin, destination, search, result))
                if responder.grounded(llm_text, result):
                    text = llm_text
            except LLMError:
                pass
        note = f"(Berangkat {jam.replace(':', '.')}, penumpang {PASSENGER_LABEL[search['passenger_type']]}.)"
        return self._reply(f"{text}\n{note}", search=search, result=result)

    def _reply(self, text, search=None, result=None, needs_clarification=False, options=None):
        return {"reply": text, "search": search, "result": result,
                "needs_clarification": needs_clarification, "options": options or [], "mode": self.mode}
