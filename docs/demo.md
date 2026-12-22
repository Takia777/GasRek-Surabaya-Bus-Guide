# Demo script

Owner: Naura. About 8 minutes. Every case below was run on the real dataset with a weekday schedule (Thursday 3 and Friday 4 Dec are weekdays) and gives the result shown. Nashwa can use the same inputs for Q1–Q10 in [`test-scenarios.md`](test-scenarios.md).

## Before the demo

- Start Neo4j Desktop and ensure the GasRek database is running.
- Import the latest transportation dataset and ontology exports.
- Start the backend and frontend.
- Open `GET /health` and verify:
  - `graph_backend`: `neo4j`
  - `neo4j`: `true`
  - `transfer_source`: `ontology/inferred/stop_groups.csv`
- If Neo4j is unavailable, resolve the connection before claiming that the demo uses the integrated graph.
- If Gemini is unavailable, the chatbot can use its configured fallback mode.

## Flow

| # | Show | Input | What the audience should see | Representation |
| --- | --- | --- | --- | --- |
| 1 | The problem | — | Three operators, 16 routes, 832 stops: hard to know which bus to take | — |
| 2 | Ontology | Protégé, run HermiT | Stops inferred as `TransferStop`; one stop group | Ontology |
| 3 | Graph | Neo4j Browser, `graph/queries/checks.cypher` query 3 and 5 | FD11 drawn as a line; Halte ITS with its routes and walking links | Graph |
| 4 | Normal search | Form: Halte ITS → Halte Tunjungan, 15:00, pelajar, semua | 3 choices. Earliest: R2 15:03, change to FD7 at Halte Kertajaya 2 (15:20), arrive 15:27, Rp2.500, 1 transfer | Graph + rules |
| 5 | Fastest | Same, filter tercepat | One route: the quickest (R2 → FD7, arrive 15:27) | Rules |
| 6 | Fare rule | Same, umum then lansia | Rp5.000, then gratis | Rules |
| 7 | Last bus left | Same, 22:30 | "Sisa rute hari ini sudah habis, tunggu besok", alternative "tidak ada" | Rules + graph |
| 8 | No route | Halte Tunjungan → RS Bdh, 10:00 | "Tidak ada rute untuk tujuan tersebut", alternative Polsek Benowo B (±970 m) | Rules + graph |
| 9 | Chatbot | "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar" | Same answer as step 4, in plain words | Chatbot |
| 10 | Follow-up | "kalau jam 11 malam?" | Same stops, new time, "sudah habis" | Chatbot |
| 11 | Ambiguous name | "Dari Manyar ke Halte ITS jam 8 pagi", then "1" | The chatbot asks which Manyar, then answers | Chatbot |

## Points to say

- The ontology decides which stops are transfer stops; the graph only walks between stops the ontology groups together.
- The graph finds possible paths; the rules decide times shown, fares, filters and messages.
- The chatbot never makes up numbers: every time and fare comes from the same search as the form.

## If something fails

| Problem | Do |
| --- | --- |
| Neo4j does not start | Continue; the backend uses the in-memory graph. Show the Neo4j part with screenshots |
| PySwip / SWI-Prolog error | Continue; the backend uses `rules/engine_fallback.py` (same rules in Python). Show `gasrek.pl` and its tests separately |
| Gemini error or slow | `CHATBOT_USE_FALLBACK=true`, restart backend |
| Frontend error | Show the same calls in http://127.0.0.1:8000/docs |
