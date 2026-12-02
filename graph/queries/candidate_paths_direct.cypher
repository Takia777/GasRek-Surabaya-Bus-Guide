// Candidate paths with NO transfer.
// One bus from the origin (or a stop of its group, reached on foot) to the destination
// (or a stop of its group). SERVES.cum_min = minutes from the first stop of that route direction.
// Params: $origin, $destination, $limit
MATCH (o:Stop {stop_id: $origin}), (d:Stop {stop_id: $destination})
MATCH (o)-[w0:TRANSFER*0..1]-(b1:Stop)<-[s1:SERVES]-(r1:Route)-[e1:SERVES]->(a1:Stop)-[w9:TRANSFER*0..1]-(d)
WHERE e1.direction = s1.direction AND e1.seq > s1.seq AND e1.cum_min > s1.cum_min
WITH r1, s1, e1, b1, a1,
     reduce(x = 0, t IN w0 | x + t.walk_min) AS walk0,
     reduce(x = 0, t IN w9 | x + t.walk_min) AS walk_after
WITH [r1.route_id + ':' + s1.direction] AS pattern,
     [{route_id: r1.route_id, direction: s1.direction, board_stop_id: b1.stop_id, board_seq: s1.seq,
       alight_stop_id: a1.stop_id, alight_seq: e1.seq, walk_before_min: walk0}] AS legs,
     walk_after,
     walk0 + (e1.cum_min - s1.cum_min) + walk_after AS score
ORDER BY score
WITH pattern, collect({legs: legs, walk_after: walk_after, score: score})[0..2] AS best
UNWIND best AS c
RETURN c.legs AS legs, c.walk_after AS walk_after_min, c.score AS score
ORDER BY score
LIMIT $limit
