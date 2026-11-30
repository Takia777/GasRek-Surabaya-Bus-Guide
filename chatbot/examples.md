# Example sentences

What the pattern-based fallback extracts. The same sentences are tested in `tests/chatbot/test_chatbot.py`. Gemini handles freer wording; these are the minimum both modes must get right.

| # | Sentence | asal | tujuan | jam | penumpang | filter |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Dari Halte ITS ke Tunjungan jam 3 sore, saya pelajar | Halte ITS | Tunjungan | 15:00 | student | — |
| 2 | dari purabaya ke kenjeran sekarang yang paling cepat | purabaya | kenjeran | now | — | fastest |
| 3 | aku mau ke unesa dari joyoboyo pukul 07.30 | joyoboyo | unesa | 07:30 | — | — |
| 4 | ITS ke Tunjungan | ITS | Tunjungan | — | — | — |
| 5 | kalau jam 5 sore? | — | — | 17:00 | — | — |
| 6 | saya lansia, dari Bratang ke Pasar Turi jam 9 pagi termurah | Bratang | Pasar Turi | 09:00 | elderly | cheapest |
| 7 | mau ke Halte Tunjungan | — | Halte Tunjungan | — | — | — |
| 8 | Terminal Purabaya - Halte ITS 13:15 | Terminal Purabaya | Halte ITS | 13:15 | — | — |
| 9 | dari halte its menuju terminal bratang jam 8 malam ya | halte its | terminal bratang | 20:00 | — | — |
| 10 | berangkat 6.45 dari benowo ke keputih mhs | benowo | keputih | 06:45 | student | — |

"—" means not mentioned: the value of the previous search is kept, or the default (current time, `general`, `all`).
