# GasRek! — Surabaya Bus Guide

> **Gas, Rek!** Tell us where you are and where you want to go. GasRek! tells you which bus to take, where to transfer, when it leaves, when you arrive, and how much it costs.

An open-source platform for finding public transportation routes, especially buses, in Surabaya. Users get the best route, schedule, fare, and other trip details. The system is built on knowledge representation: **ontology, graph, and rules**.

This project was created to fulfill the Final Project of the **Knowledge-Based Systems Engineering** course (*Rekayasa Sistem Berbasis Pengetahuan*), Department of Informatics, Institut Teknologi Sepuluh Nopember (ITS), 2026.

> **Status:** Core components, web interface, ontology, and Neo4j graph integration are available. Website scenarios Q1–Q10 have been tested using both MemoryGraph and Neo4j. Chatbot currently uses fallback mode, while Gemini API integration remains to be verified.

---

## Table of contents

1. [Background](#background)
2. [What GasRek! does](#what-gasrek-does)
3. [Example](#example)
4. [Scope](#scope)
5. [How it works: three knowledge representations](#how-it-works-three-knowledge-representations)
6. [Architecture](#architecture)
7. [Tech stack](#tech-stack)
8. [Repository structure](#repository-structure)
9. [Team](#team)
10. [Task division](#task-division)
11. [Timeline](#timeline)
12. [Test scenarios](#test-scenarios)
13. [Getting started](#getting-started)
14. [Contributing](#contributing)
15. [License](#license)

---

## Background

Surabaya has several city bus services: **Suroboyo Bus**, **Wira Wiri Suroboyo** (feeder) and **Trans Semanggi Suroboyo**. Together they cover much of the city, but for a passenger, especially a newcomer, it is hard to answer simple questions:

- Which bus goes from here to my destination?
- Do I need to change buses, and where?
- Is there still a bus at this hour, or has the last one left?
- How long will it take, and how much will it cost?

The information exists, but it is scattered across apps, articles and route maps, and stop names differ between sources. GasRek! puts this knowledge in one place and answers these questions directly, from the passenger's point of view.

## What GasRek! does

The passenger enters an **origin stop**, a **destination stop** and a **departure time**, by filling in a form or by typing a sentence in the chatbot. GasRek! returns:

| Output | Description |
| --- | --- |
| Departure and arrival time | When the bus leaves the origin stop and when it reaches the destination |
| Travel duration | Total time, including waiting time at transfer stops |
| Remaining routes for today | All routes still available for the rest of the day; departures that have already passed are hidden |
| Transfers | Which bus to take, where to get off, and which bus to change to |
| Total fare | Based on the operator's fare rules and passenger type (general, student, elderly, child, disabled or veteran) |
| Stops passed | The ordered list of stops along the trip |
| Total distance | Distance of the whole trip in kilometers |
| Route map | The route drawn on a map |

Additional behaviour:

- **Fastest or cheapest filter.** When selected, only **one** route is shown: the quickest (counted from the chosen time to arrival, waiting included) or the one with the lowest fare.
- **No more buses today.** If routes exist but all have finished for the day, the system shows *"Sisa rute hari ini sudah habis, tunggu besok"* (remaining routes for today have ended, please wait until tomorrow).
- **No route.** If no route connects the two stops, the system shows *"Tidak ada rute untuk tujuan tersebut"* (no route available for that destination).
- **Nearest alternative stop.** In both cases above, the system suggests the nearest alternative stop that does have a route, or says *"tidak ada"* (none) if there is none.
- **Chatbot.** Users can ask in everyday language, for example *"Aku di Halte ITS, mau ke Tunjungan jam 3 sore"* (I'm at ITS stop, going to Tunjungan at 3 pm). The chatbot reads the question and explains the answer; route, schedule and fare information come from the backend and transportation data.

## Example

> **Rina** has just moved to Surabaya to study at ITS. This afternoon she wants to go to Tunjungan. She does not know which bus to take, where to change, or whether buses still run in the evening. She only knows the stop where she stands and her destination.

She types: *"Dari Halte ITS ke Tunjungan, berangkat jam 15.00, saya pelajar."*

GasRek! answers with every route still available today. For example, she can take R2 from ITS, get off at Halte Kertajaya 2, and continue using FD7 to Tunjungan. For each route it shows the departure and arrival times, duration, stops passed, distance and total student fare. If she asks for the fastest route, she gets one route only. If she asks after the final departure, she is informed that today's routes have ended and is shown the nearest alternative stop when available.

## Scope

**In scope**

- **Area:** Surabaya. The current processed dataset covers 29 of 31 kecamatan, plus Terminal Purabaya in Waru, Sidoarjo.
- **Operators (3):** Suroboyo Bus, Wira Wiri Suroboyo, Trans Semanggi Suroboyo.
- **Knowledge:** operators, routes, stops in both directions, stop order, operating hours, headway, fares and fare rules, transfer stops, stop coordinates.
- **Interface:** web application with a search form, results view and chatbot.

**Out of scope**

- Real-time bus position and traffic conditions.
- Ticket purchase and payment.
- Other operators and modes (DAMRI, trains, angkot, ride-hailing).
- Exact per-stop timetables from the operator. Times are **estimated** from operating hours, headway and travel time between stops.

**Data sources:** Moovit as the standard source for routes, stops, hours and headway; news articles for routes not available on Moovit; OpenStreetMap for stop coordinates; cross-checked against the official GOBIS app. Details, dataset counts, processing methods and limitations are documented in [`data/README.md`](data/README.md).

## How it works: three knowledge representations

GasRek! uses three knowledge representations as three layers. Each one has its own job, and each one produces a result that is visible in the application.

| Representation | Tool | Role in GasRek! | Visible result |
| --- | --- | --- | --- |
| **Ontology** | OWL, built in Protégé | Defines the vocabulary: what an Operator, Route, Stop, Fare and TransferStop are, and how they relate. Acts as the schema of the data and infers new facts. | `TransferStop` is inferred by HermiT. StopGroup membership comes from the dataset, while Python aggregates route membership to identify multi-route transfer candidates. |
| **Graph** | Neo4j (primary), MemoryGraph (testing and optional fallback) | Stores stops and the order in which routes visit them. Finds paths from origin to destination, including transfers, and finds the nearest stop by coordinates. | Candidate routes, stops passed, total distance, nearest alternative stop. |
| **Rules** | SWI-Prolog (or a Python rule module) | Makes decisions that depend on time and conditions: fare calculation, hiding departed buses, end-of-service and no-route messages, choosing alternatives, fastest or cheapest filter. | Total fare, remaining routes only, "routes have ended" or "no route" messages, the single fastest or cheapest route. |

**Why this split?** Each task goes to the representation that is strongest at it. The ontology captures *meaning and categories*, the graph is fast at *paths and distances*, and rules express *decisions that change with time and conditions*. Any of them could do some of the others' work, but this split keeps every representation doing real work and makes the reasoning easy to explain.

**Flow of one search**

1. Processed CSV datasets are prepared and used by both the ontology population process and the graph import process.
2. The ontology defines transportation concepts and relationships. HermiT infers `TransferStop` individuals, while Python exports StopGroup mappings and route aggregation.
3. The processed transportation CSV files and ontology export CSV files are used by the graph import process to build the transportation network in Neo4j.
4. The user submits a search through the web form or chatbot. The chatbot (if used) extracts origin, destination, time, passenger type and preference.
5. The backend uses Neo4j as its primary graph provider to find candidate routes. MemoryGraph remains available for isolated testing and optional fallback execution.
6. The **rules** compute times and fares, remove departed buses, apply the filter, and decide which message and alternative to show.
7. The interface shows the result; the chatbot explains it in plain language.

## Architecture

```mermaid
flowchart LR
    U[User] --> FE[Web interface<br/>form + results + map]
    U --> CB[Chatbot]
    CB -->|origin, destination, time| API
    FE --> API[Backend API]

    D[Processed data<br/>CSV] --> O[Ontology<br/>OWL / Protégé]
    D --> GI[Graph import process]
    O -->|inferred CSV exports| GI
    GI --> G[(Neo4j)]

    API --> G
    API --> R[Rules engine<br/>Prolog / Python]
    G -->|candidate paths, distance,<br/>nearest stop| API
    R -->|fare, filter, messages| API

    API --> FE
    API --> CB

    MG[MemoryGraph<br/>testing / fallback] -.-> API
```

See [`docs/architecture.md`](docs/architecture.md) for details and [`docs/api-contract.md`](docs/api-contract.md) for the interface between components.

## Tech stack

| Part | Technology |
| --- | --- |
| Ontology | OWL 2, Protégé 5.6, HermiT reasoner, Owlready2 (Python) for populating and exporting inferred facts |
| Graph database | Neo4j Desktop, Cypher; data loaded from CSV |
| Rules | SWI-Prolog 9 + PySwip, with Python fallback |
| Backend | Python 3.11, FastAPI |
| Frontend | React (Vite), Leaflet with OpenStreetMap tiles |
| Chatbot | Google Gemini API (free tier) with function calling, plus a pattern-based fallback |
| Data preparation | Python, CSV |

The stack and design decisions are recorded in [`docs/architecture.md`](docs/architecture.md).

## Repository structure

```
GasRek-Surabaya-Bus-Guide/
├── README.md               Project overview (this file)
├── CONTRIBUTING.md         Team workflow: branches, commit messages, pull requests
├── LICENSE
├── .gitignore
├── .gitattributes
├── .env.example            Template for local settings (copy to .env)
├── .github/
│   └── pull_request_template.md
├── docs/
│   ├── architecture.md     Components and how they connect
│   ├── api-contract.md     Requests and responses between components
│   ├── test-scenarios.md   Test cases Q1–Q10 and their results
│   ├── demo.md             Demo script with real stops
│   ├── evidence/           Screenshots for test scenarios and integration
│   └── tasks/              Task sheet and checklist for each member
│       ├── naura.md
│       ├── nashwa.md
│       └── fathiya.md
├── data/                   Route, stop and fare data
│   ├── raw/                Data as collected, per source
│   └── processed/          Clean data used by the system
├── ontology/               OWL ontology (Protégé)
├── graph/                  Neo4j import scripts and Cypher queries
│   ├── import/
│   └── queries/
├── rules/                  Prolog rules for time, fare and alternatives
├── backend/                API that connects graph and rules
├── chatbot/                Chatbot: understanding questions, explaining answers
├── frontend/               Web interface
├── scripts/                Double-click shortcuts for Windows (import, start, tests)
└── tests/                  Automated and manual tests
```

## Team

| Name | Student ID (NRP) | Main responsibility |
| --- | --- | --- |
| Naura Taqiyya Mazi | 5025241119 | Project lead, graph (Neo4j), backend API, chatbot |
| Nashwa Aulia Putri Diansyah | 5025241064 | Data, ontology (Protégé), test scenarios, documentation |
| Fathiya Nayla Husna Wibowo | 5025241204 | Rules engine, web interface |

## Task division

The dataset for the whole of Surabaya was completed on 21 November, so every member starts directly on their components.

| Area | Naura | Nashwa | Fathiya |
| --- | --- | --- | --- |
| Data collection | Done (21 Nov) | Done (21 Nov) | Done (21 Nov) |
| Knowledge representation | Graph model, import, routing queries | Ontology: classes, properties, inference | Rules: time, fare, filter, alternatives |
| Application | Backend API, chatbot | — | Web interface (form, results, map, chat panel) |
| Testing and documentation | Integration, demo | Test scenarios Q1–Q10, ontology validation, final documentation | UI testing |

Detailed tasks, specifications and checklists:

- [Naura — graph, backend, chatbot](docs/tasks/naura.md)
- [Nashwa — data, ontology, testing, documentation](docs/tasks/nashwa.md)
- [Fathiya — rules, web interface](docs/tasks/fathiya.md)

## Timeline

Duration: **2 weeks**, from **Friday 20 November 2026** to **Friday 4 December 2026**.

| Phase | Dates | Goal | Done when |
| --- | --- | --- | --- |
| 1. Setup | Fri 20 – Sun 22 Nov | Repository ready, tools installed, everyone has read their task sheet, the data format and the API contract | Everyone can open the repo and run the tools |
| 2. Data | Sat 21 Nov | Routes and stops of 3 operators for the whole of Surabaya collected and cleaned | **Done.** `data/processed/` complete (see [`data/README.md`](data/README.md)) |
| 3. Build | Mon 23 – Sat 28 Nov | Ontology, graph, rules, backend, interface and chatbot built in parallel | Each component works on its own with sample data |
| 4. Integration | Sat 28 Nov – Tue 1 Dec | Components connected end to end | A search from the interface returns a real answer |
| 5. Testing and fixes | Tue 1 – Thu 3 Dec | Q1–Q10 tested, bugs fixed, documentation written | Test results recorded with supporting evidence |
| 6. Final | Fri 4 Dec | Final check, demo rehearsal | Demo runs from start to finish without help |

**Original project checkpoints:** a full demo run on Thu 3 Dec. Integration verification and final documentation continued after the initial schedule; see the member task sheets for the latest progress.

## Test scenarios

The team documents ten scenarios covering route search, ontology inference, route filtering, service availability, no-route handling, chatbot interaction and passenger fares.

| ID | Scenario | Expected result |
| --- | --- | --- |
| Q1 | Trip that needs one transfer | Route with one transfer and the correct transfer stop |
| Q2 | Transfer stop identification | A stop served by at least two routes is classified as `TransferStop` by the ontology |
| Q3 | Search at a normal hour | Multiple route choices with times, duration, fare and journey details |
| Q4 | Fastest filter | One route with the shortest duration from the selected departure time |
| Q5 | Cheapest filter | One route with the lowest applicable fare |
| Q6 | Search after the last bus | `ended_today` message and nearest alternative stop, if available |
| Q7 | Destination with no route | `no_route` message and nearest alternative stop, if available |
| Q8 | Normal chatbot question | Chatbot extracts search parameters and returns route information |
| Q9 | Ambiguous stop name | Chatbot asks the user to clarify the intended stop before searching |
| Q10 | Passenger fare comparison | Fare differs according to the selected passenger category and documented fare rules |

Full inputs, expected and actual results, notes, and screenshot evidence are documented in [`docs/test-scenarios.md`](docs/test-scenarios.md).

The website scenarios Q1–Q10 have been checked using both MemoryGraph and the live Neo4j graph backend. The results were consistent with the documented expected behaviour. The chatbot currently uses fallback mode, so these tests do not establish live Gemini API integration.

## Getting started

Steps for Windows, from the repository folder. The `scripts/` folder has double-click shortcuts for each step.

**Requirements:** Python 3.11 or newer, Neo4j Desktop, Node.js 20 (frontend), Protégé 5.6 (ontology), SWI-Prolog 9 (rules).

1. Copy `.env.example` to `.env` and fill in `NEO4J_PASSWORD` and, if using the Gemini chatbot, `LLM_API_KEY` (free Gemini key from https://aistudio.google.com/apikey). Never commit `.env`.
2. Install the Python packages:

   ```bash
   pip install -r backend/requirements.txt
   ```

3. Start the local GasRek Neo4j instance in Neo4j Desktop. Configure the connection in `.env`:

   ```env
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_local_password
   GRAPH_BACKEND=neo4j
   ```

4. Import the transportation network and ontology exports:

   ```bash
   python graph/import/import_graph.py --reset
   ```

   Use `--reset` only when you intentionally want to clear and rebuild the target database. It deletes existing graph data. Verify the database URI and target instance before running it, and back up important data first.

5. Start the API:

   ```bash
   uvicorn backend.app.main:app --reload
   ```

   Open http://127.0.0.1:8000/docs to try `GET /stops`, `POST /routes/search` and `POST /chat`.

6. Check `GET /health`. For a live Neo4j configuration, verify that `neo4j` is `true` and `graph_backend` is `neo4j`.

7. Run the automated tests:

   ```bash
   python -m pytest tests -q
   ```

   The automated test suite can use MemoryGraph through its test configuration and does not replace live Neo4j integration testing.

8. Start the frontend in a separate terminal:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   See [`frontend/README.md`](frontend/README.md) for details.

MemoryGraph remains available for isolated testing and optional fallback operation. The chatbot can also use its pattern-based fallback when Gemini credentials or connectivity are unavailable. `GET /health` reports which components are active.

## Contributing

This is a team project. The workflow (branches, commit messages, pull requests) is documented in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

Released under the [MIT License](LICENSE).