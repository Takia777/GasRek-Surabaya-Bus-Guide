
# Test scenarios

Owner: Nashwa. Inputs and expected results are based on `docs/demo.md`, `docs/api-contract.md`, and `data/processed/`. Run every case on the integrated system and record the actual result.

| ID | Scenario | Input (origin → destination, time, passenger, filter) | Expected result | Representation tested | Result | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Q1 | Trip with one transfer | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, `student`, `all` | R2 departs at 15:03, transfer to FD7 at Halte Kertajaya 2 (`STP0159`) at 15:20, arrive at Halte Tunjungan at 15:27. One transfer, 24 minutes, Rp2,500. | Graph + ontology | | |
| Q2 | Transfer stop between two routes | Stop ID `STP0021` — Halte Alun Alun Contong | Classified as `TransferStop` by HermiT; served by FD7, R1 and SBT. | Ontology | | |
| Q3 | Search at a normal hour | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, `student`, `all` | Three route choices are displayed. The earliest documented option is R2 → FD7 via Halte Kertajaya 2, arriving at 15:27, with duration, fare, stops and distance displayed. | Graph + rules | | |
| Q4 | Fastest filter | Same origin, destination, time and passenger as Q3, filter `fastest` | Exactly one route is displayed: the fastest route, R2 → FD7, arriving at 15:27 in the documented weekday scenario. | Rules | | |
| Q5 | Cheapest filter | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 15:00, `general`, `cheapest` | Exactly one route with the lowest applicable fare is displayed. If fares are equal, the faster route is selected, followed by fewer transfers. | Rules | | |
| Q6 | After the last bus | Halte ITS (`STP0535`) → Halte Tunjungan (`STP0120`), 22:30, `student`, `all` | Status `ended_today`; message: "Sisa rute hari ini sudah habis, tunggu besok". The documented weekday demo returns no alternative stop ("tidak ada"). | Rules + graph | | |
| Q7 | Destination with no route | Halte Tunjungan (`STP0120`) → RS Bdh (`STP0016`), 10:00, `general`, `all` | Status `no_route`; message: "Tidak ada rute untuk tujuan tersebut" and nearest alternative Polsek Benowo B (`STP0015`), approximately 970 m away, as documented in the demo. | Rules + graph | | |
| Q8 | Chatbot question | "Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar" | Chatbot extracts the search parameters and provides the same route information as Q3. | Chatbot | | |
| Q9 | Ambiguous stop name in chat | "Dari Manyar ke Halte ITS jam 8 pagi", then select option "1" | Chatbot asks which Manyar stop is intended, presents available options, and continues the search after the user selects one. | Chatbot | | |
| Q10 | Passenger fare comparison | Same trip as Q3, tested separately with `general` and `elderly`, filter `all` | General fare: Rp5,000. Elderly fare: free, according to the documented fare rules. | Rules | | |

Result values: **pass**, **fail**, or **pass with note**.

The documented time results are based on the weekday demonstration in `docs/demo.md`. The backend selects the service calendar using the server's current date. If testing on a Saturday or Sunday, record the actual result for that service day instead of forcing the weekday expected result.

Expected results are not actual test results. Fill in the Result and Notes columns only after running each scenario on the integrated application.
