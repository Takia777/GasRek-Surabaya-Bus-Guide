# Architecture

GasRek! has three knowledge representation layers (ontology, graph, and rules) behind one backend API, which serves the web interface and the chatbot.

## Components

| Component | Folder | Owner | Responsibility |
| --- | --- | --- | --- |
| Data | `data/` | Nashwa | Routes, stops, coordinates, schedules, and fares of 3 operators in clean CSV |
| Ontology | `ontology/` | Nashwa | Defines transportation concepts and relationships; HermiT infers TransferStop individuals, while Python aggregates StopGroup route membership for graph integration |
| Graph | `graph/` | Naura | Stores the transportation network; finds paths, distances, and nearest stops |
| Rules | `rules/` | Fathiya | Evaluates time, fare, filters, service availability, messages, and alternatives |
| Backend | `backend/` | Naura | API that connects graph queries, rules, and chatbot services |
| Chatbot | `chatbot/` | Naura | Converts natural-language questions into search parameters and explains search results |
| Frontend | `frontend/` | Fathiya | Search form, route results, journey details, map, and chat panel |

## Data flow

The processed transportation datasets are used by both the ontology and graph components. The ontology produces additional inferred information that is exported to CSV and integrated into the graph database.

```mermaid
flowchart TD
    raw[data/raw<br/>per operator] -->|clean, merge, assign IDs| proc[data/processed]

    proc -->|population using Owlready2| onto[Ontology<br/>gasrek.owl]

    onto -->|HermiT reasoning<br/>and Python export| inf[ontology/inferred<br/>transfer_stops.csv<br/>stop_groups.csv]

    proc -->|processed transportation data| imp[Graph import process]
    inf -->|inferred ontology data| imp

    imp --> neo[(Neo4j)]

    proc -->|schedule, fare, and stop details| backend[Backend data layer]
```

The processed datasets provide the main transportation information, while ontology exports enrich the graph with inferred transfer-stop classifications and StopGroup relationships.

## Search flow

Users can search for routes through either the web search form or the chatbot. Both interfaces send search parameters to the backend API.

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant C as Chatbot
    participant B as Backend
    participant G as Graph
    participant R as Rules

    alt Web search
        U->>F: Enter origin, destination, time, and passenger type
        F->>B: Search request
    else Chatbot search
        U->>C: "Dari ITS ke Tunjungan jam 3 sore"
        C->>B: Extracted search parameters
    end

    B->>G: Find candidate paths (maximum 2 transfers)
    G-->>B: Candidate paths, stops, and distances

    B->>R: Paths, departure time, passenger type, and filter
    R-->>B: Departure, arrival, fare, selected routes, and message

    alt No route or services have ended
        B->>G: Find nearest alternative stops
        G-->>B: Alternative stop information
    end

    alt Web search
        B-->>F: Search results
        F-->>U: Display route details and map
    else Chatbot search
        B-->>C: Search results
        C-->>U: Explain results in plain Indonesian
    end
```

## Design decisions

| Decision | Reason |
| --- | --- |
| Transfer stops come from the ontology, not from a graph query | HermiT classifies a Stop as TransferStop when it is served by at least two different routes. This keeps the ontology responsible for defining transfer-stop knowledge. |
| StopGroup information is aggregated during ontology export | StopGroup membership comes from the processed dataset. Python aggregates the routes serving all stops in each group to identify multi-route walking-transfer candidates. This is data processing, not a separate OWL class inference. |
| Processed CSV and ontology exports are both used during graph import | Processed CSV provides the transportation network, while ontology exports provide additional transfer-stop and StopGroup information. |
| Backend uses Neo4j as the graph database when available | Neo4j supports graph traversal and route searching. MemoryGraph is provided as a local fallback when Neo4j is unavailable. |
| Stop and schedule details are retained in the backend data layer | Processed transportation data provides stop details, schedules, fares, and other information required by the search and rules processes. |
| Times are estimated from first departure, headway, and travel time | Operators do not publish complete per-stop timetables. |
| Maximum 2 transfers per trip | Keeps search fast and results realistic for passengers. |
| Chatbot never produces routes, times, or fares independently | Answers must come from the knowledge base and be verifiable. |
| Rules in SWI-Prolog, called through PySwip | Prolog demonstrates rule-based representation. If PySwip does not run on Windows, the same rules are implemented in Python (`rules/engine_fallback.py`) while the `.pl` file remains the documented rule base. |
| Neo4j data loaded from CSV, not through neosemantics | Simpler setup on Windows; ontology inferred facts are exported to CSV and loaded through the graph importer. |
| Chatbot uses the Gemini API free tier | Supports natural-language interaction and function calling. A pattern-based fallback keeps the demo available without internet access or API quota. |
| Frontend in React + Leaflet | Provides an interactive web interface and displays routes using OpenStreetMap tiles without requiring a separate map API key. |
| One public repository on Naura's account (`Takia777`), MIT license | Open-source project; one place for code, data, and documentation. |

## Current implementation status

The backend supports both Neo4j and MemoryGraph configurations. During the latest local website testing, the health endpoint reported `graph_backend: memory` and `neo4j: false`. The chatbot was also running in fallback mode with `llm: false`.

Therefore, the documented search flow represents the intended integrated architecture, while live Neo4j and Gemini integration still require final verification.

## Change log

| Date | Change | By |
| --- | --- | --- |
| 2026-11-20 | Initial architecture | Team |
| 2026-12-05 | Clarified TransferStop reasoning and StopGroup aggregation in the ontology workflow | Nashwa |
| 2026-12-22 | Updated data flow, search flow, and runtime configuration to reflect the latest ontology, graph, and backend architecture | Nashwa |