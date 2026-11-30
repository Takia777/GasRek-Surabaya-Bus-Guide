// Nearest stops to a point, within a radius (rule R8: 1 km), outside the given stop group.
// Params: $lat, $lon, $radius_m, $limit, $exclude_group ('' for none)
WITH point({latitude: $lat, longitude: $lon}) AS p
MATCH (n:Stop)
WHERE n.group_id <> $exclude_group AND point.distance(n.location, p) <= $radius_m
RETURN n.stop_id AS stop_id, toInteger(round(point.distance(n.location, p))) AS distance_m
ORDER BY distance_m
LIMIT $limit
