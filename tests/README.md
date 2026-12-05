
# Tests

| Folder | Content | Owner |
| --- | --- | --- |
| `rules/` | One test per rule R1–R12 | Fathiya |
| `graph/` | Path, nearest stop and stop search queries on sample data | Naura |
| `ontology/` | Validates exported TransferStop results and StopGroup mappings against the processed source datasets | Nashwa |
| `scenarios/` | End-to-end scenarios Q1–Q10 from [`docs/test-scenarios.md`](../docs/test-scenarios.md) | Nashwa, with Naura |

Run all automated tests from the repository root:

```bash
python -m pytest tests -q
```

Ontology output tests validate:
- TransferStop IDs and their route connections.
- Stop-to-StopGroup mappings.
- Group-level route aggregation.
- Multi-route StopGroup classification flags.

These tests validate exported CSV data. They do not run HermiT or require a live Neo4j database.
