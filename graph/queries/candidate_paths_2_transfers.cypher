// Candidate paths with TWO transfers (the maximum).
// Same idea as candidate_paths_1_transfer.cypher with a third bus. Never the same route in the same direction twice;
// a bus may not get off at a place an earlier bus already went through (no doubling back).
// Params: $origin, $destination, $limit
MATCH (o:Stop {stop_id: $origin}), (d:Stop {stop_id: $destination})
MATCH (o)-[w0:TRANSFER*0..1]-(b1:Stop)<-[s1:SERVES]-(r1:Route)-[e1:SERVES]->(a1:Stop)
WHERE e1.direction = s1.direction AND e1.seq > s1.seq AND e1.cum_min > s1.cum_min
  AND a1.group_id <> o.group_id AND a1.group_id <> d.group_id
WITH o, d, w0, b1, s1, r1, e1, a1,
     [(r1)-[sx:SERVES]->(x) WHERE sx.direction = s1.direction AND s1.seq <= sx.seq <= e1.seq | x.group_id] AS passed1
MATCH (a1)-[w1:TRANSFER*0..1]-(b2:Stop)<-[s2:SERVES]-(r2:Route)-[e2:SERVES]->(a2:Stop)
WHERE NOT (r2 = r1 AND s2.direction = s1.direction) AND e2.direction = s2.direction AND e2.seq > s2.seq AND e2.cum_min > s2.cum_min
  AND NOT a2.group_id IN passed1 AND a2.group_id <> d.group_id
WITH d, w0, b1, s1, r1, e1, a1, w1, b2, s2, r2, e2, a2,
     passed1 + [(r2)-[sy:SERVES]->(y) WHERE sy.direction = s2.direction AND s2.seq <= sy.seq <= e2.seq | y.group_id] AS passed2
MATCH (a2)-[w2:TRANSFER*0..1]-(b3:Stop)<-[s3:SERVES]-(r3:Route)-[e3:SERVES]->(a3:Stop)-[w9:TRANSFER*0..1]-(d)
WHERE NOT (r3 = r1 AND s3.direction = s1.direction)
  AND NOT (r3 = r2 AND s3.direction = s2.direction) AND e3.direction = s3.direction AND e3.seq > s3.seq AND e3.cum_min > s3.cum_min
  AND NOT a3.group_id IN passed2
WITH r1, s1, e1, b1, a1, r2, s2, e2, b2, a2, r3, s3, e3, b3, a3,
     reduce(x = 0, t IN w0 | x + t.walk_min) AS walk0,
     reduce(x = 0, t IN w1 | x + t.walk_min) AS walk1,
     reduce(x = 0, t IN w2 | x + t.walk_min) AS walk2,
     reduce(x = 0, t IN w9 | x + t.walk_min) AS walk_after
WITH [r1.route_id + ':' + s1.direction, r2.route_id + ':' + s2.direction, r3.route_id + ':' + s3.direction] AS pattern,
     [{route_id: r1.route_id, direction: s1.direction, board_stop_id: b1.stop_id, board_seq: s1.seq,
       alight_stop_id: a1.stop_id, alight_seq: e1.seq, walk_before_min: walk0},
      {route_id: r2.route_id, direction: s2.direction, board_stop_id: b2.stop_id, board_seq: s2.seq,
       alight_stop_id: a2.stop_id, alight_seq: e2.seq, walk_before_min: walk1},
      {route_id: r3.route_id, direction: s3.direction, board_stop_id: b3.stop_id, board_seq: s3.seq,
       alight_stop_id: a3.stop_id, alight_seq: e3.seq, walk_before_min: walk2}] AS legs,
     walk_after,
     walk0 + (e1.cum_min - s1.cum_min) + walk1 + (e2.cum_min - s2.cum_min)
       + walk2 + (e3.cum_min - s3.cum_min) + walk_after + 20 AS score
ORDER BY score
WITH pattern, collect({legs: legs, walk_after: walk_after, score: score})[0..2] AS best
UNWIND best AS c
RETURN c.legs AS legs, c.walk_after AS walk_after_min, c.score AS score
ORDER BY score
LIMIT $limit
