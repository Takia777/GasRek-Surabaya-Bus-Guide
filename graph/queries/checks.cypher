
// 1. Node counts

MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(DISTINCT n) AS total
ORDER BY label;


// 2. Relationship counts

MATCH ()-[r]->()
RETURN type(r) AS relationship_type, count(r) AS total
ORDER BY relationship_type;


// 3. TransferStop validation

MATCH (s:Stop:TransferStop)
RETURN count(s) AS transfer_stop_count;


// 4. TransferStop and serving routes

MATCH (s:Stop:TransferStop)
RETURN
    s.stop_id AS stop_id,
    s.name AS stop_name,
    s.routes AS serving_routes,
    size(coalesce(s.routes, [])) AS route_count
ORDER BY route_count DESC, stop_name
LIMIT 50;


// 5. StopGroup distribution

MATCH (s:Stop)
RETURN
    count(s) AS total_stops,
    count(DISTINCT s.group_id) AS unique_stop_groups,
    count(CASE WHEN s.group_id IS NULL THEN 1 END) AS stops_without_group;


// 6. Check StopGroup GRP0399

MATCH (s:Stop {group_id: 'GRP0399'})
RETURN
    s.stop_id AS stop_id,
    s.name AS stop_name,
    s.group_id AS group_id,
    s.routes AS serving_routes
ORDER BY s.stop_id;


// 7. Walking transfer relationships

MATCH (a:Stop)-[r:TRANSFER]->(b:Stop)
RETURN
    a.stop_id AS from_stop,
    a.name AS from_name,
    b.stop_id AS to_stop,
    b.name AS to_name,
    r.distance_m AS distance_m,
    r.walk_min AS walking_minutes
ORDER BY r.distance_m
LIMIT 50;


// 8. Check route FD11

MATCH p = (a:Stop)-[:NEXT {route_id: 'FD11'}]->(b:Stop)
RETURN p
LIMIT 100;


// 9. Check connections around Halte ITS

MATCH (s:Stop {name: 'Halte ITS'})-[r]-(x)
RETURN s, r, x;


// 10. Stops without StopGroup

MATCH (s:Stop)
WHERE s.group_id IS NULL
RETURN s.stop_id, s.name;


// 11. Route-Stop serving relationships

MATCH (r:Route)-[rel:SERVES]->(s:Stop)
RETURN
    count(rel) AS total_serves,
    count(DISTINCT s) AS connected_stops,
    count(DISTINCT r) AS connected_routes;


// 12. Verify STP0021

MATCH (s:Stop {stop_id: 'STP0021'})
RETURN
    labels(s) AS stop_labels,
    s.stop_id AS stop_id,
    s.name AS stop_name,
    s.group_id AS group_id,
    s.routes AS serving_routes;


// 13. Stops without serving routes

MATCH (s:Stop)
WHERE s.routes IS NULL OR size(s.routes) = 0
RETURN s.stop_id, s.name;


// 14. Duplicate transfer relationships

MATCH (a:Stop)-[r:TRANSFER]->(b:Stop)
WITH a, b, count(r) AS relationship_count
WHERE relationship_count > 1
RETURN
    a.stop_id AS from_stop,
    b.stop_id AS to_stop,
    relationship_count;
