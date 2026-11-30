# Demo script

Owner: Naura. About 8 minutes. Every case below was run on the real dataset (Monday timetable) and gives the result shown; times can differ by a few minutes on Saturday or Sunday. Nashwa can use the same inputs for Q1–Q10 in [`test-scenarios.md`](test-scenarios.md).

## Before the demo

- Neo4j Desktop running, graph imported, backend started (`scripts/start-backend.bat`), frontend started.
- Open `GET /health`: `graph_backend` should be `neo4j`, `transfer_source` should be `ontology/inferred/...`.
- Weak internet? Set `CHATBOT_USE_FALLBACK=true` in `.env` and restart the backend. Neo4j off? The backend switches to the in-memory graph by itself.

## Flow

| # | Show | Input | What the audience should see | Representation |
| --- | --- | --- | --- | --- |
| 1 | The problem | — | Three operators, 16 routes, 832 stops: hard to know which bus to take | — |
| 2 | Ontology | Protégé, run HermiT | Stops inferred as `TransferStop`; one stop group | Ontology |
| 3 | Graph | Neo4j Browser, `graph/queries/checks.cypher` query 3 and 5 | FD11 drawn as a line; Halte ITS with its routes and walking links | Graph |
| 4 | Normal search | Form: Halte ITS → Halte Tunjungan, 15:00, pelajar, semua | Several buses; earliest R2 15:16, change to FD7 at Halte Pemuda, arrive 15:45, Rp2.500, 1 transfer | Graph + rules |
| 5 | Fastest | Same, filter tercepat | One route: the one that arrives first | Rules |
| 6 | Fare rule | Same, umum then lansia | Rp5.000, then gratis | Rules |
| 7 | Last bus left | Same, 21:30 | "Sisa rute hari ini sudah habis, tunggu besok", alternative "tidak ada" | Rules + graph |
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
| Gemini error or slow | `CHATBOT_USE_FALLBACK=true`, restart backend |
| Frontend error | Show the same calls in http://127.0.0.1:8000/docs |
