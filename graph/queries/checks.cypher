// Manual checks to paste into Neo4j Browser after the import. Not used by the backend.

// 1. Counts (expected: 832 Stop, 16 Route, 3 Operator)
MATCH (n) RETURN labels(n)[0] AS label, count(*) AS total ORDER BY label;

// 2. Relationship counts (SERVES = 1,201 rows of route_stops.csv, NEXT = 1,201 - 32 directions = 1,169)
MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS total ORDER BY type;

// 3. Draw one route (FD11, both directions)
MATCH p = (:Stop)-[:NEXT {route_id: 'FD11'}]->(:Stop) RETURN p;

// 4. Transfer stops inferred by the ontology (label TransferStop)
MATCH (s:TransferStop) RETURN s.name, s.routes ORDER BY s.name LIMIT 50;

// 5. Everything around Halte ITS
MATCH (s:Stop {name: 'Halte ITS'})-[r]-(x) RETURN s, r, x;
