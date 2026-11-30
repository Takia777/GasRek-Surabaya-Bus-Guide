"""Chatbot tests: the 10 example sentences, the conversation flow, and Gemini (mocked, no internet).

Run from the repo root:  python -m pytest tests/chatbot -q
"""
from datetime import date

import httpx
import pytest

from backend.app.main import graph, net
from chatbot import fallback, responder
from chatbot.extractor import Gemini
from chatbot.service import ChatService

MONDAY = date(2026, 11, 23)

EXAMPLES = [
    ("Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar",
     {"asal": "Halte ITS", "tujuan": "Tunjungan", "jam": "15:00", "jenis_penumpang": "student"}),
    ("dari purabaya ke kenjeran sekarang yang paling cepat",
     {"asal": "purabaya", "tujuan": "kenjeran", "jam": "now", "filter": "fastest"}),
    ("aku mau ke unesa dari joyoboyo pukul 07.30", {"asal": "joyoboyo", "tujuan": "unesa", "jam": "07:30"}),
    ("ITS ke Tunjungan", {"asal": "ITS", "tujuan": "Tunjungan"}),
    ("kalau jam 5 sore?", {"asal": None, "tujuan": None, "jam": "17:00"}),
    ("saya lansia, dari Bratang ke Pasar Turi jam 9 pagi termurah",
     {"asal": "Bratang", "tujuan": "Pasar Turi", "jam": "09:00", "jenis_penumpang": "elderly", "filter": "cheapest"}),
    ("mau ke Halte Tunjungan", {"asal": None, "tujuan": "Halte Tunjungan"}),
    ("Terminal Purabaya - Halte ITS 13:15", {"asal": "Terminal Purabaya", "tujuan": "Halte ITS", "jam": "13:15"}),
    ("dari halte its menuju terminal bratang jam 8 malam ya",
     {"asal": "halte its", "tujuan": "terminal bratang", "jam": "20:00"}),
    ("berangkat 6.45 dari benowo ke keputih mhs",
     {"asal": "benowo", "tujuan": "keputih", "jam": "06:45", "jenis_penumpang": "student"}),
]


@pytest.mark.parametrize("text,expected", EXAMPLES)
def test_fallback_examples(text, expected):
    got = fallback.extract(text)
    for k, v in expected.items():
        assert got[k] == v, (k, got)


def test_greeting_and_help():
    assert fallback.extract("halo")["maksud"] == "sapaan"
    assert fallback.extract("gimana caranya")["maksud"] == "bantuan"


@pytest.fixture
def bot():
    return ChatService(net, graph, llm=Gemini(api_key=""))  # no key: fallback mode


def test_full_question(bot):
    r = bot.handle("s1", "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar", MONDAY)
    assert r["mode"] == "fallback" and not r["needs_clarification"]
    assert r["search"]["passenger_type"] == "student" and r["search"]["departure_time"] == "15:00"
    assert r["result"]["status"] == "ok"
    first = r["result"]["routes"][0]
    assert first["departure_time"].replace(":", ".") in r["reply"]  # numbers come from the result


def test_follow_up_keeps_previous_search(bot):
    bot.handle("s2", "Dari Halte ITS ke Tunjungan jam 3 sore", MONDAY)
    r = bot.handle("s2", "kalau jam 11 malam?", MONDAY)
    assert r["search"]["departure_time"] == "23:00"
    assert r["result"]["status"] == "ended_today"
    assert "Sisa rute hari ini sudah habis, tunggu besok" in r["reply"]


def test_ambiguous_stop_asks_back_then_continues(bot):  # scenario Q9
    r = bot.handle("s3", "Dari Manyar ke Halte ITS jam 8 pagi", MONDAY)
    assert r["needs_clarification"] and len(r["options"]) >= 2
    r = bot.handle("s3", "1", MONDAY)
    assert not r["needs_clarification"] and r["result"]["status"] in ("ok", "ended_today", "no_route")


def test_missing_origin_then_bare_name(bot):
    r = bot.handle("s4", "mau ke Terminal Purabaya", MONDAY)
    assert "dari halte mana" in r["reply"].lower()
    r = bot.handle("s4", "Halte ITS", MONDAY)
    assert r["search"]["origin_stop_id"] and r["result"] is not None


def test_unknown_stop(bot):
    r = bot.handle("s5", "dari galaxy mall ke halte its", MONDAY)
    assert "tidak menemukan" in r["reply"]


# ----------------------------------------------------------------- Gemini, mocked
def _gemini(responses):
    """Gemini client whose HTTP calls return the given responses in order (int = HTTP error code)."""
    calls = iter(responses)

    def handler(request):
        item = next(calls)
        return httpx.Response(item) if isinstance(item, int) else httpx.Response(200, json=item)

    return Gemini(api_key="test", client=httpx.Client(transport=httpx.MockTransport(handler)))


def _call(args):
    return {"candidates": [{"content": {"parts": [{"functionCall": {"name": "isi_pencarian", "args": args}}]}}]}


def _text(t):
    return {"candidates": [{"content": {"parts": [{"text": t}]}}]}


ITS_TUNJUNGAN = {"maksud": "cari_rute", "asal": "Halte ITS", "tujuan": "Halte Tunjungan",
                 "jam": "15:00", "jenis_penumpang": "student"}


def _expected_first_route():
    from backend.app.search import run_search
    bot = ChatService(net, graph, llm=Gemini(api_key=""))
    res = run_search(net, graph, {"origin_stop_id": bot.resolve("Halte ITS")[1],
                                  "destination_stop_id": bot.resolve("Halte Tunjungan")[1],
                                  "departure_time": "15:00", "passenger_type": "student"}, MONDAY)
    return res["routes"][0]


def test_gemini_extract_and_grounded_reply():
    first = _expected_first_route()
    good = f"Naik {first['legs'][0]['route_id']} pukul {first['departure_time'].replace(':', '.')}."
    llm = _gemini([_call(ITS_TUNJUNGAN), _text(good)])
    r = ChatService(net, graph, llm=llm).handle("g1", "dari its ke tunjungan jam 3 sore, pelajar", MONDAY)
    assert r["mode"] == "gemini" and r["reply"].startswith(good)


def test_gemini_invented_numbers_are_rejected():
    llm = _gemini([_call(ITS_TUNJUNGAN), _text("Naik FD99 pukul 03.33, tarif Rp1.234.")])
    r = ChatService(net, graph, llm=llm).handle("g2", "dari its ke tunjungan jam 3 sore", MONDAY)
    assert "FD99" not in r["reply"] and "Yang paling awal" in r["reply"]  # template reply used instead


def test_gemini_down_uses_fallback():
    llm = _gemini([500, 500])
    r = ChatService(net, graph, llm=llm).handle("g3", "Dari Halte ITS ke Tunjungan jam 3 sore", MONDAY)
    assert r["result"]["status"] == "ok"
    assert llm.last_ok is False
