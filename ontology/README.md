
# Ontology

Owner: Nashwa. Task sheet: [`docs/tasks/nashwa.md`](../docs/tasks/nashwa.md).

## 1. Overview

The GasRek Ontology represents public transportation knowledge in Surabaya using Web Ontology Language (OWL). It describes the relationships between transportation operators, bus routes, bus stops, stop groups, areas, fares, and passenger types.

The ontology is developed using Protégé and populated with transportation data from CSV files using Python and Owlready2. HermiT Reasoner is used to infer bus stops that can serve as transfer points based on their route connections.

## 2. Ontology Classes

The ontology consists of eight main classes:

| Class | Description |
|---|---|
| Operator | Represents public transportation operators. |
| Route | Represents available bus routes. |
| Stop | Represents individual bus stops. |
| StopGroup | Represents groups of bus stops within the same location. |
| TransferStop | A subclass of Stop representing stops served by at least two different routes. |
| Area | Represents geographical areas or districts. |
| Fare | Represents transportation fare information. |
| PassengerType | Represents passenger categories. |

`TransferStop` is defined as a subclass of `Stop` and is classified automatically through reasoning.

## 3. Object Properties

The ontology uses eight object properties to describe relationships between individuals.

| Object Property | Domain | Range |
|---|---|---|
| operatedBy | Route | Operator |
| servesStop | Route | Stop |
| isServedBy | Stop | Route |
| partOfGroup | Stop | StopGroup |
| hasStop | StopGroup | Stop |
| locatedIn | Stop | Area |
| hasFare | Operator | Fare |
| forPassengerType | Fare | PassengerType |

Inverse property relationships:
- `servesStop` and `isServedBy`
- `partOfGroup` and `hasStop`

## 4. Data Properties

The ontology contains seven data properties:

| Data Property | Domain | Data Type |
|---|---|---|
| name | General | xsd:string |
| latitude | Stop | xsd:decimal |
| longitude | Stop | xsd:decimal |
| firstDeparture | Route | xsd:string |
| lastDeparture | Route | xsd:string |
| headwayMinutes | Route | xsd:decimal |
| fareAmount | Fare | xsd:decimal |

## 5. Knowledge Population

Transportation data is collected and stored in CSV files under `data/processed/`.

Python and Owlready2 are used to convert the CSV datasets into ontology individuals and relationships.

The population process includes:
- Creating transportation operator individuals.
- Creating bus route individuals.
- Creating bus stop individuals.
- Creating stop group and area individuals.
- Creating fare and passenger type individuals.
- Establishing relationships between routes, stops, operators, and stop groups.
- Declaring route individuals as different individuals for correct cardinality reasoning.

### Population Results

| Entity | Number of Individuals |
|---|---:|
| Operators | 3 |
| Routes | 16 |
| Stops | 832 |
| StopGroups | 514 |
| Areas | 30 |
| Fares | 18 |
| PassengerTypes | 6 |
| Unique Route-Stop Relationships | 1,090 |

Total: **1,419 named individuals.**

## 6. Knowledge Reasoning

HermiT Reasoner is used to classify individuals based on the ontology's logical definitions.

The main inference rule is:

`TransferStop ≡ Stop and (isServedBy min 2 Route)`

This means that a bus stop is classified as a `TransferStop` if it is served by at least two different bus routes. All route individuals are declared different to ensure that the minimum cardinality restriction works correctly.

### Inference Results

The HermiT reasoning process successfully identified:

- 158 individuals classified as `TransferStop`.

These inferred individuals represent bus stops that can serve as transfer points between different routes.

## 7. Stop Group Processing

Stop groups are used to represent bus stops located within the same geographical location.

The `stop_groups.csv` output contains:
- 832 stop-to-stop-group mappings.
- 514 unique stop groups.
- 115 multi-route stop group candidates.

These candidates are identified by aggregating the routes serving individual stops within the same stop group.

**Note:** The 115 multi-route stop groups are generated through Python data processing, not through a separate OWL class inference. The ontology retains eight classes.

## 8. Output Files

The inference export process generates two CSV files:

| File | Description |
|---|---|
| `transfer_stops.csv` | Contains stops inferred as `TransferStop` by HermiT. |
| `stop_groups.csv` | Contains stop-to-group mappings and aggregated route information for transfer analysis. |

These outputs are intended to support integration with the Neo4j graph database.

## 9. Project Structure

```text
ontology/
├── gasrek.owl
├── README.md
├── requirements.txt
│
├── scripts/
│   ├── populate.py
│   └── export_inferred.py
│
├── inferred/
│   ├── transfer_stops.csv
│   └── stop_groups.csv
│
└── images/
```

## 10. How to Run

Run the following commands from the project root directory.

### Install Dependencies

```bash
pip install -r ontology/requirements.txt
```

### Step 1: Populate the Ontology

```bash
python ontology/scripts/populate.py
```

This script converts transportation CSV datasets into OWL individuals and relationships.

### Step 2: Run Reasoning and Export Results

```bash
python ontology/scripts/export_inferred.py
```

This script loads the populated ontology, executes HermiT reasoning, extracts inferred `TransferStop` individuals, and generates the CSV outputs in `ontology/inferred/`.

**Requirements:** Python, Owlready2, and Java Runtime Environment.

## 11. Integration

The ontology and inference outputs are used as knowledge sources for the GasRek system. The exported CSV files can be integrated into Neo4j to support transfer point identification and bus route planning.

The graph importer uses the ontology export files when they are available:
- `transfer_stops.csv` supplies the `TransferStop` label for stop nodes.
- `stop_groups.csv` supplies StopGroup membership and aggregated route information for walking-transfer candidates.

If the ontology export files are not available, the graph importer can use the processed StopGroup dataset as a fallback. The active source can be checked through the backend `GET /health` endpoint using the `transfer_source` field.

## 12. Validation

The ontology export results are validated against the processed transportation datasets.

The validation checks include:

- Every exported `TransferStop` exists in `data/processed/stops.csv`.
- Every exported `TransferStop` is served by at least two different routes in `data/processed/route_stops.csv`.
- The exported route IDs and route counts match the source route-stop relationships.
- Every source stop has exactly one corresponding StopGroup mapping.
- StopGroup IDs match the source `group_id` values.
- Aggregated group routes match the routes serving all member stops.
- Multi-route group flags match the number of distinct routes serving each group.

### Current validation snapshot

| Validation item | Result |
|---|---:|
| TransferStop individuals | 158 |
| StopGroup mappings | 832 |
| Unique StopGroups | 514 |
| Multi-route StopGroup candidates | 115 |
| Duplicate stop IDs in exports | 0 |
| Missing stop-to-group mappings | 0 |

Automated validation is implemented in:

`tests/ontology/test_ontology_outputs.py`

Run the tests from the repository root:

```bash
python -m pytest tests/ontology -q
```

These tests validate the exported CSV files against the source datasets. They do not replace the HermiT reasoning process or live Neo4j integration testing.
