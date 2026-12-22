# GasRek! Ontology

Owner: Nashwa. Task sheet: [`docs/tasks/nashwa.md`](../docs/tasks/nashwa.md).

## 1. Overview

The GasRek! ontology represents Surabaya's public transportation network using an OWL-based knowledge model. It describes transportation operators, routes, individual stops, geographical stop groups, administrative areas, passenger categories, and fare information. The ontology is populated from the processed datasets in `data/processed/` and classified using the HermiT reasoner.

## 2. Ontology Statistics

The current ontology dataset contains:

| Component | Count |
|---|---:|
| Operators | 3 |
| Routes | 16 |
| Individual Stops | 883 |
| StopGroups | 514 |
| Areas | 30 |
| PassengerTypes | 6 |
| Fares | 18 |
| Unique Route-Stop relationships | 1,141 |
| Inferred TransferStops | 158 |
| Multi-route StopGroup candidates | 115 |

The dataset revision separates 51 previously merged stop identities while preserving all 832 legacy Stop IDs.

## 3. Main Ontology Classes

| Class | Description |
|---|---|
| `Operator` | Public transportation service operators. |
| `Route` | Individual bus routes operated by an operator. |
| `Stop` | An individual physical bus stop with its own Stop ID. |
| `StopGroup` | A geographical group containing nearby individual stops. |
| `TransferStop` | A stop classified as a transfer location by the reasoner. |
| `Area` | Administrative area associated with a stop. |
| `Fare` | Fare information associated with an operator. |
| `PassengerType` | Passenger categories used in fare classification. |

## 4. Object Properties

| Property | Domain | Range | Description |
|---|---|---|---|
| `operatedBy` | Route | Operator | Associates a route with its operator. |
| `servesStop` | Route | Stop | Connects a route to a stop it serves. |
| `isServedBy` | Stop | Route | Identifies routes serving a stop. |
| `partOfGroup` | Stop | StopGroup | Assigns an individual stop to a geographical group. |
| `hasStop` | StopGroup | Stop | Lists the stops belonging to a group. |
| `locatedIn` | Stop | Area | Associates a stop with its administrative area. |
| `hasFare` | Operator | Fare | Associates an operator with fare information. |
| `forPassengerType` | Fare | PassengerType | Specifies the passenger category for a fare. |

## 5. Stop and StopGroup Modelling

The ontology distinguishes between an individual stop and its geographical group.

A `Stop` represents one individual physical stop and has a unique Stop ID.

A `StopGroup` represents a geographical collection of nearby stops that may support walking transfers.

For example, two stops located on opposite sides of a road can have separate Stop IDs while belonging to the same StopGroup.

This model preserves individual stop identities while allowing the system to identify potential transfer locations.

### Current Stop Dataset

| Item | Count |
|---|---:|
| Legacy Stop IDs preserved | 832 |
| Newly separated Stop IDs | 51 |
| Total individual Stops | 883 |
| StopGroups | 514 |

The mapping between original Moovit stop identifiers and legacy Stop IDs is stored in:

`data/raw/legacy_stop_id_map.csv`

## 6. TransferStop Classification

The `TransferStop` class is used to identify stops satisfying the ontology's transfer-related classification conditions.

The HermiT reasoner evaluates the ontology axioms and infers class membership. A stop is classified as a `TransferStop` when it is served by at least two different route individuals, according to the ontology definition.

Current classification snapshot:

| Result | Count |
|---|---:|
| Inferred TransferStops | 158 |
| Multi-route StopGroup candidates | 115 |

A multi-route StopGroup candidate is a geographical group served by multiple routes. It indicates a potential walking-transfer opportunity and does not necessarily represent a formally designated interchange facility.

The exported `stop_groups.csv` is a mapping and aggregation dataset for integration with the graph component. It is not itself an inferred `TransferStopGroup` class export.

### Example of Inferred TransferStop

One example verified in Protégé is:

| Stop ID | Stop Name | Serving Routes | Inferred Class |
|---|---|---|---|
| `STP0021` | Halte Alun Alun Contong | FD7, R1, SBT | `TransferStop` |

The individual `STP0021` appears under the inferred `TransferStop` class in Protégé. Its object property assertions show that it is served by three different route individuals: FD7, R1, and SBT. This satisfies the ontology's minimum-cardinality condition of at least two routes.

**Evidence:**

![HermiT classification of STP0021](../docs/evidence/q2/Q2_hermit_inference.png)

## 7. Ontology Directory Structure

| File or Directory | Description |
|---|---|
| `gasrek.owl` | Main OWL ontology containing populated individuals and relationships. |
| `scripts/populate.py` | Reads processed CSV files and populates ontology individuals. |
| `scripts/export_inferred.py` | Runs HermiT and exports classified results. |
| `inferred/transfer_stops.csv` | Exported TransferStop classification results. |
| `inferred/stop_groups.csv` | Stop-to-StopGroup mapping and route aggregation for graph integration. |
| `images/` | Protégé screenshots documenting the ontology structure and reasoning process. |

## 8. Population and Inference Workflow

Run the following commands from the repository root.

### Step 1 — Generate processed datasets

```bash
python data/scripts/build_db.py
python data/scripts/build_times.py
```

### Step 2 — Populate the ontology

```bash
python ontology/scripts/populate.py
```

The population script reads processed datasets and creates or updates the corresponding OWL individuals and relationships.

### Step 3 — Run HermiT and export inferred data

```bash
python ontology/scripts/export_inferred.py
```

This process:
1. Loads `gasrek.owl`.
2. Runs the HermiT reasoner.
3. Retrieves inferred `TransferStop` individuals.
4. Generates StopGroup mapping data.
5. Writes the results into `ontology/inferred/`.

Java Runtime Environment is required to execute HermiT.

## 9. Validation

The ontology output is checked through automated tests.

Run:

```bash
python -m pytest tests/ontology -q
```

The current ontology validation snapshot reports:

| Validation | Result |
|---|---:|
| Ontology tests | 3 passed |
| Source Stops | 883 |
| Exported Stop mappings | 883 |
| Duplicate exported Stop IDs | 0 |
| Stop name mismatches | 0 |
| StopGroup count | 514 |
| HermiT inferred TransferStops | 158 |

The `STP0021` example is also visually verified in Protégé through the inferred class view and its serving-route assertions.

These results represent the validated local dataset snapshot. They do not by themselves confirm that the same data has been imported into a live Neo4j database.

## 10. Integration with the Graph Component

The ontology exports two datasets for downstream integration:

- `transfer_stops.csv`
- `stop_groups.csv`

The graph component can use individual Stop IDs, geographical StopGroup relationships, route coverage, and inferred transfer classifications.

Following the separation of 51 stop identities, graph integration must use the updated dataset containing 883 individual Stops.

The ontology export files have been generated and validated locally. Their live integration with Neo4j must be verified through the graph import process and database validation queries before the integrated system can be considered fully validated.

The graph dataset and its automated tests must be synchronized with the updated Stop count and identifiers before the integrated system can be considered fully validated.

## 11. Limitations

- TransferStop classification depends on the ontology axioms and available route relationships.
- A multi-route StopGroup is a potential transfer location, not necessarily an officially designated interchange.
- Walking distance and pedestrian accessibility require additional geographical validation.
- The ontology represents a dataset snapshot and does not provide real-time vehicle positions.
- The exported mapping files must be regenerated whenever the processed stop or route relationships change.
