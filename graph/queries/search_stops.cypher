// Stop name search for autocomplete, on names and aliases. $q is lower case.
// Exact name first, then names that start with $q, then names that contain it.
// The backend adds typo-tolerant matches when this returns too few.
// Params: $q, $limit
MATCH (s:Stop)
WITH s, toLower(s.name) AS n, toLower(coalesce(s.aliases, '')) AS a
WHERE n CONTAINS $q OR a CONTAINS $q
RETURN s.stop_id AS stop_id,
       CASE WHEN n = $q THEN 0 WHEN n STARTS WITH $q THEN 1 ELSE 2 END AS rank
ORDER BY rank, s.name
LIMIT $limit
