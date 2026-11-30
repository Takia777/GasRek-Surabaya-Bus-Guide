# Chatbot

Owner: Naura. Task sheet: [`docs/tasks/naura.md`](../docs/tasks/naura.md).

The chatbot is the friendly front door of GasRek!. It reads a question in everyday Indonesian, extracts the origin, destination, time, passenger type and preference, runs the same search as the form, and explains the result. Endpoint: `POST /chat` in [`docs/api-contract.md`](../docs/api-contract.md).

## Principles

- **Never invent routes, times or fares.** Every number in a reply comes from the search result. A reply written by Gemini is checked first: if it contains a time, fare or route code that is not in the result, the template reply is used instead.
- Ask back when a stop name is ambiguous ("Manyar", "Pasar Turi", "Gubeng"), with numbered choices.
- Reply in short, plain Indonesian, step by step.
- Keep working without the LLM: when there is no API key, the key is wrong, the quota runs out or the internet is down, the pattern-based fallback takes over for that message.

## Files

| File | Content |
| --- | --- |
| `service.py` | The whole flow: read the message, remember the session, resolve stop names, search, reply |
| `extractor.py` | Gemini client: function calling `isi_pencarian` to read the message, and writing the reply |
| `fallback.py` | Pattern-based reader used without the LLM |
| `responder.py` | Template reply and the grounding check for Gemini's reply |
| `prompts/extract.md` | Instructions for reading a message |
| `prompts/respond.md` | Instructions for writing a reply |
| `examples.md` | Example sentences and what the chatbot extracts |

## Setup

1. Make a free Gemini API key at https://aistudio.google.com/apikey (sign in with a Google account, "Create API key").
2. Put it in `.env`: `LLM_API_KEY=...`. `LLM_MODEL` may stay empty (default `gemini-2.5-flash`).
3. Restart the backend. `GET /health` shows `"chatbot_mode": "gemini"`.

Set `CHATBOT_USE_FALLBACK=true` to force the pattern-based mode, for example during a demo with weak internet.

## What a conversation looks like

| User | Chatbot |
| --- | --- |
| Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar | Steps of the earliest bus, arrival, duration, fare, distance, plus other choices |
| kalau jam 11 malam? | Same stops and passenger, new time → "Sisa rute hari ini sudah habis, tunggu besok" |
| yang termurah jam 7 pagi | Same stops, cheapest filter, 07:00 |
| Dari Manyar ke Halte ITS | "Ada beberapa halte yang cocok dengan Manyar ... Maksudnya yang mana?" + numbered list |
| 1 | Search continues with the first choice |
| mau ke Terminal Purabaya | "Mau berangkat dari halte mana?" |
| Halte ITS | Search runs with Halte ITS as origin |

A session (`session_id`) remembers the last search for 2 hours, so follow-ups only need to say what changes. Without a time, the chatbot uses the current time in Surabaya.

## Limits

- Only stop names from the dataset are understood, not places such as malls or campuses that are not a stop name ("Galaxy Mall" gets "Aku tidak menemukan halte ...").
- Only today's schedule; "besok" is not understood yet.

## Tests

`python -m pytest tests/chatbot -q` runs the 10 example sentences, the conversation flow, and the Gemini path with a fake Gemini (no internet or key needed).
