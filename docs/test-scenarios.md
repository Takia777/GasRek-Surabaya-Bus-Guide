# Test scenarios

Owner: Nashwa.

The test scenarios are derived from the team's demonstration cases in `docs/demo.md`, the API specifications in `docs/api-contract.md`, the ontology inference outputs, and the processed transportation datasets.

All scenarios were tested through the GasRek web interface using both MemoryGraph and Neo4j as graph backends. The results were reported as consistent across both graph implementations. Existing Q1–Q10 screenshots are retained as representative journey evidence; Neo4j integration is supported by the separate database validation and backend health evidence.

## Test Scenarios

| ID | Scenario | Input (origin → destination, time, passenger, filter) | Expected result | Representation tested | Result | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Q1 | Trip with one transfer | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, all | R2 → FD7 via Halte Kertajaya 2. Arrival 15:27, one transfer, 24 minutes, Rp2,500. | Graph + ontology | PASS | Three route alternatives returned. The first route matched the expected departure, arrival, duration, transfer, fare, and distance. Results were consistent using MemoryGraph and Neo4j. |
| Q2 | Transfer stop identification | STP0021 — Halte Alun Alun Contong | Classified as `TransferStop` by HermiT; served by FD7, R1 and SBT. | Ontology + graph | PASS with note | Protégé and Neo4j validation confirmed STP0021 as `TransferStop`, with serving routes FD7, R1 and SBT. The website journey through the stop was demonstrated using R1. The website did not separately demonstrate FD7 and SBT journeys. |
| Q3 | Search at a normal hour | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, all | Three route choices displayed with journey information. | Graph + rules | PASS | Same execution as Q1. Three route alternatives and journey details were displayed consistently using MemoryGraph and Neo4j. |
| Q4 | Fastest filter | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, fastest | Exactly one fastest route displayed. | Rules | PASS | One route was displayed. The fastest-filter result was consistent using MemoryGraph and Neo4j. |
| Q5 | Cheapest filter | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, cheapest | Exactly one route with the lowest applicable student fare displayed. | Rules | PASS | One route was displayed. The cheapest-filter result was consistent using MemoryGraph and Neo4j. |
| Q6 | After the last bus | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 22:30, student, all | Status `ended_today` and the corresponding message displayed; alternative stop may be unavailable. | Rules + graph | PASS | The website displayed "Sisa rute hari ini sudah habis, tunggu besok" and showed "tidak ada" for the nearest alternative stop. Results were consistent using both graph backends. |
| Q7 | Destination with no route | Halte ITS (`STP0535`) → RS Bdh (`STP0016`), 10:00, student, all | Status `no_route` and nearest alternative stop displayed. | Rules + graph | PASS | The website displayed "Tidak ada rute untuk tujuan tersebut" and suggested Polsek Benowo B. Results were consistent using MemoryGraph and Neo4j. |
| Q8 | Chatbot question | "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar" | Chatbot extracts search parameters and returns route information. | Chatbot + graph | PASS with note | Chatbot extracted the origin, destination, departure time, and passenger category, then returned three route alternatives consistent with Q1. The graph backend was Neo4j during the repeated test; the chatbot itself remained in fallback mode. Gemini API integration has not been verified. |
| Q9 | Ambiguous stop name | "Dari Manyar ke Halte ITS jam 8 pagi", then select "Manyar Indah A" (option 3) | Chatbot asks the user to clarify the intended stop, presents available options, and continues the route search after selection. | Chatbot + graph | PASS with note | Five matching stop options were presented. The user selected Manyar Indah A, and the chatbot returned FD11 with a journey summary and detail view. The graph backend was Neo4j during the repeated test; the chatbot remained in fallback mode. Gemini API integration has not been verified. |
| Q10 | Passenger fare comparison | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, tested separately with general and elderly passengers, all. | General fare Rp5,000 and elderly fare free, according to documented rules. | Rules + graph | PASS | The website displayed three route alternatives for both categories. General passengers were charged Rp5,000, while elderly passengers were charged Rp0 for the same journey options. Results were consistent using MemoryGraph and Neo4j. |

Result values: **pass**, **fail**, **pass with note**, or **pending**.

The documented time results are based on the weekday demonstration in `docs/demo.md`. The backend selects the service calendar using the server's current date. If testing on a different service day, actual results should be recorded according to the applicable service schedule.

Expected results are not actual test results. Any differences between the documented input and the executed test must be stated in the Notes column.

## Detailed Test Results and Evidence

### Q1 — Trip with one transfer

**Input:** Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, all.

**Actual result:** Three route alternatives were displayed. The first route was R2 → FD7 via Halte Kertajaya 2.

- Departure: 15:03.
- Arrival: 15:27.
- Duration: 24 minutes.
- Transfers: 1.
- Total fare: Rp2,500.
- Total distance: 12.5 km.

**Result:** PASS.

The MemoryGraph and Neo4j executions returned consistent route results. The existing screenshots are retained as representative journey evidence; the Neo4j backend is separately verified by the health-check and graph-validation evidence.

**Evidence:**

![Q1 route options](evidence/q1/Q1_route_options.png)

![Q1 route details](evidence/q1/Q1_route_detail.png)

### Q2 — Transfer stop identification

**Input:** STP0021 — Halte Alun Alun Contong.

**Expected result:** The stop is classified as `TransferStop` by HermiT and served by FD7, R1, and SBT.

**Actual result:** Protégé successfully classified STP0021 as `TransferStop`. Its object property assertions show three serving routes: FD7, R1, and SBT. Neo4j validation confirmed the `Stop` and `TransferStop` labels and the three route values. The website also successfully displayed a journey through Halte Alun Alun Contong using route R1. Separate website journeys for FD7 and SBT were not captured.

**Result:** PASS with note.

**Evidence:**

![Q2 R1 route options](evidence/q2/Q2_R1_route_options.png)

![Q2 R1 route details](evidence/q2/Q2_R1_route_detail.png)

![Q2 HermiT inference](evidence/q2/Q2_hermit_inference.png)

### Q3 — Search at a normal hour

**Input:** Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, all.

**Actual result:** Three route alternatives were displayed, including R2 → FD7 as the first option. Journey details, transfer information, travel duration, fare, distance, and route map were successfully displayed.

**Result:** PASS.

The same execution was used for Q1. Results were consistent using MemoryGraph and Neo4j.

**Evidence:**

![Q3 multiple route options](evidence/q3/Q1_route_options.png)

### Q4 — Fastest filter

**Input:** Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, fastest.

**Actual result:** The website displayed exactly one route after the fastest filter was selected. The displayed journey was 15:03–15:27, with a duration of 24 minutes, one transfer, and a fare of Rp2,500.

**Result:** PASS.

The MemoryGraph and Neo4j executions returned consistent results.

**Evidence:**

![Q4 fastest filter](evidence/q4/Q4_fastest_filter.png)

### Q5 — Cheapest filter

**Input:** Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, student, cheapest.

**Actual result:** The website displayed exactly one route after the cheapest filter was selected. The displayed journey was 15:03–15:27, with a duration of 24 minutes, one transfer, and a fare of Rp2,500.

**Result:** PASS.

The MemoryGraph and Neo4j executions returned consistent results.

**Evidence:**

![Q5 cheapest filter](evidence/q5/Q5_cheapest_filter.png)

### Q6 — After the last bus

**Input:** Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 22:30, student, all.

**Actual result:** The website displayed the message "Sisa rute hari ini sudah habis, tunggu besok" and showed "tidak ada" for the nearest alternative stop.

**Result:** PASS.

The service availability result was consistent using MemoryGraph and Neo4j.

**Evidence:**

![Q6 service ended](evidence/q6/Q6_service_ended.png)

### Q7 — Destination with no route

**Input:** Halte ITS (`STP0535`) → RS Bdh (`STP0016`), 10:00, student, all.

**Actual result:** The website displayed "Tidak ada rute untuk tujuan tersebut" and suggested Polsek Benowo B as the nearest alternative stop.

**Result:** PASS.

The no-route handling and alternative-stop result were consistent using MemoryGraph and Neo4j.

**Evidence:**

![Q7 no route and alternative](evidence/q7/Q7_no_route_alternative.png)

### Q8 — Chatbot question

**Input:** "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar".

**Actual result:** The chatbot successfully interpreted the origin, destination, departure time, and passenger category. It returned three route alternatives and displayed a journey summary consistent with Q1.

**Result:** PASS with note.

The repeated route search used Neo4j as the graph backend. The chatbot itself remained in fallback mode; Gemini API integration has not been verified.

**Evidence:**

![Q8 chatbot normal question](evidence/q8/Q8_chatbot_normal.png)

### Q9 — Ambiguous stop name

**Input:** "Dari Manyar ke Halte ITS jam 8 pagi", then select "Manyar Indah A" (option 3).

**Expected result:** The chatbot asks the user to clarify which Manyar stop is intended, presents available options, and continues the route search after selection.

**Actual result:** The chatbot identified five matching stops and requested clarification. After the user selected Manyar Indah A, the chatbot successfully returned a route using FD11 from Manyar Indah A to Halte ITS. The journey departed at 08:18 and arrived at 08:24, with a duration of 6 minutes, no transfer, and a fare of Rp2,500. The user could also open the detailed journey view.

**Result:** PASS with note.

The repeated route search used Neo4j as the graph backend. The chatbot itself remained in fallback mode; Gemini API integration has not been verified.

**Evidence:**

![Q9 ambiguous stop options](evidence/q9/Q9_ambiguous_stop_options.png)

![Q9 selected stop result](evidence/q9/Q9_selected_stop_result.png)

![Q9 selected stop detail](evidence/q9/Q9_selected_stop_detail.png)

### Q10 — Passenger fare comparison

**Input:** Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, tested separately with general and elderly passengers, all.

**Expected result:** The system returns the applicable general fare of Rp5,000 and free fare for elderly passengers, according to the documented fare rules.

**Actual result:** The website displayed three route alternatives for both passenger categories. For the same origin, destination, departure time, and route filter, the general passenger results showed a fare of Rp5,000, while the elderly passenger results showed Rp0.

**Result:** PASS.

The fare results were consistent using MemoryGraph and Neo4j.

**Evidence:**

![Q10 general passenger fare](evidence/q10/Q10_general_fare.png)

![Q10 elderly passenger fare](evidence/q10/Q10_elderly_fare.png)

## Neo4j Integration Evidence

The following screenshots support the live Neo4j integration used during the repeated Q1–Q10 tests:

- `evidence/neo4j/neo4j_01_stop_count.png`

![alt text](evidence/neo4j/neo4j_01_stop_count.png)

- `evidence/neo4j/neo4j_02_transfer_stop_count.png`

![alt text](evidence/neo4j/neo4j_02_transfer_stop_count.png)

- `evidence/neo4j/neo4j_03_route_operator_count.png`

![alt text](evidence/neo4j/neo4j_03_route_operator_count.png)

- `evidence/neo4j/neo4j_04_STP0021_validation.png`

![alt text](evidence/neo4j/neo4j_04_STP0021_validation.png)

- `evidence/neo4j/neo4j_05_serves_relationship.png`

![alt text](evidence/neo4j/neo4j_05_serves_relationship.png)

- `evidence/neo4j/neo4j_06_next_relationship.png`

![alt text](evidence/neo4j/neo4j_06_next_relationship.png)

- `evidence/neo4j/neo4j_07_transfer_relationship.png`

![alt text](evidence/neo4j/neo4j_07_transfer_relationship.png)

- `evidence/neo4j/neo4j_08_backend_health.png`

![alt text](evidence/neo4j/neo4j_08_backend_health.png)

These database and health-check screenshots are shared integration evidence. Separate duplicate screenshots for every Q scenario are not required when the website results are consistent with the existing representative journey evidence.

## Testing Summary

The test scenarios cover ontology reasoning, graph traversal, rule-based decisions, and chatbot interaction. All Q1–Q10 scenarios were tested through the GasRek web interface using both MemoryGraph and Neo4j as graph backends. The results were reported as consistent with the documented expected behavior.

Neo4j integration was verified through the backend health endpoint, which reported `neo4j: true` and `graph_backend: neo4j`, and through direct database validation of Stop nodes, TransferStop labels, routes, operators, and graph relationships.

The chatbot remained in fallback mode during testing. The rules engine used the Python fallback implementation (`rules.engine_fallback`). Therefore, these tests do not establish live Gemini API or SWI-Prolog integration.

The full automated test suite completed successfully with 40 passed tests and no failures. One Starlette deprecation warning was reported but did not affect the test results.

Screenshots are stored in `docs/evidence/` as supporting documentation.
