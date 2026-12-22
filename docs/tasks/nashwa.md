# Tugas Nashwa Aulia Putri Diansyah (5025241064)

**Peran:** penanggung jawab **data**, **ontologi (Protégé)**, **skenario uji**, dan **dokumentasi akhir**.

**Batas waktu awal:** Jumat, 4 Desember 2026.

**Pembaruan progres:** 22 Desember 2026. Dataset dan ontology telah diperbarui, divalidasi, dan diintegrasikan ke Neo4j. Pengujian Q1–Q10 telah dilakukan melalui website GasRek menggunakan MemoryGraph dan Neo4j dengan hasil yang konsisten. Full automated test suite berhasil dengan 40 passed dan 0 failed. Chatbot masih menggunakan fallback mode dan rules engine masih menggunakan Python fallback.

Kamu memegang "kamus" dan "bahan baku" sistem. Semua komponen lain bergantung pada data yang kamu satukan dan istilah yang kamu definisikan di ontologi.

---

## 1. Tanggung jawab

1. **Data Wira Wiri:** mengumpulkan semua rute Wira Wiri Suroboyo di seluruh Surabaya.
2. **Penggabungan data:** menyatukan data tiga operator, menyeragamkan nama halte, memberi ID, dan mengecek kesalahan.
3. **Koordinat halte:** mengisi dan memvalidasi koordinat semua halte.
4. **Ontologi:** membangun ontologi di Protégé dan menghasilkan fakta hasil inferensi.
5. **Skenario uji:** menyusun, menjalankan, dan mendokumentasikan skenario pengujian Q1–Q10.
6. **Dokumentasi akhir:** merapikan README dan dokumen di `docs/`, termasuk skenario uji dan evidence pengujian.

## 2. Spesifikasi

### 2.1 Data

- Format dan kolom mengikuti [`data/README.md`](../../data/README.md).
- Setiap halte memiliki `stop_id` unik dengan format `STP0001`.
- Setiap halte memiliki `group_id` untuk menunjukkan keanggotaan dalam kelompok geografis.
- Halte A/B yang memiliki identitas individual berbeda tetap mempunyai Stop ID masing-masing, tetapi dapat berada dalam StopGroup yang sama.
- Data mentah disimpan di `data/raw/`, sedangkan data bersih disimpan di `data/processed/`.
- Setiap rute memiliki informasi sumber dan tanggal pengambilan.
- Perubahan ID lama harus mempertahankan identitas halte sebelumnya.

**Ringkasan dataset terbaru:**

| Item | Jumlah |
|---|---:|
| Operators | 3 |
| Routes | 16 |
| Route directions | 32 |
| Legacy Stop IDs preserved | 832 |
| Newly separated Stop IDs | 51 |
| Total Stops | 883 |
| Stop visits in `route_stops.csv` | 1,201 |
| StopGroups | 514 |
| Scheduled trips | 1,870 |
| Stop times | 72,756 |
| Kecamatan covered | 29 of 31, plus Terminal Purabaya in Waru, Sidoarjo |

**Pengecekan data wajib:**

- Tidak ada `stop_id` ganda.
- Setiap rute memiliki arah yang sesuai dengan sumber.
- Urutan halte tidak berubah tanpa alasan yang jelas.
- Setiap halte memiliki koordinat atau ditandai untuk pemeriksaan manual.
- Koordinat berada pada lokasi yang masuk akal.
- Nama halte pada `route_stops.csv` harus sesuai dengan `stops.csv`.
- Setiap Stop harus memiliki Group yang valid.
- Seluruh ID lama harus mempertahankan identitasnya.

**Migrasi identitas halte:**

- Sebanyak 832 Stop ID lama dipertahankan.
- Sebanyak 51 Stop ID baru ditambahkan.
- Total menjadi 883 Stop.
- Mapping 886 raw Moovit ID disimpan di `data/raw/legacy_stop_id_map.csv`.
- Empat pasangan yang sebelumnya mengalami pertukaran identitas telah diperbaiki.

### 2.2 Ontologi

**Kelas minimal**

| Kelas | Keterangan |
|---|---|
| `Operator` | Suroboyo Bus, Wira Wiri, Trans Semanggi |
| `Route` | Satu rute bus |
| `Stop` | Satu halte individual |
| `StopGroup` | Kumpulan halte dalam satu kelompok geografis |
| `TransferStop` | Halte tempat perpindahan bus (hasil inferensi) |
| `Area` | Kecamatan atau wilayah |
| `PassengerType` | Umum, pelajar, lansia, anak, disabilitas, veteran |
| `Fare` | Tarif per operator dan jenis penumpang |

**Properti minimal**

- Objek: `operatedBy`, `servesStop`, `isServedBy`, `partOfGroup`, `hasStop`, `locatedIn`, `hasFare`, `forPassengerType`.
- Data: `name`, `latitude`, `longitude`, `firstDeparture`, `lastDeparture`, `headwayMinutes`, `fareAmount`.

**Inferensi**

1. `TransferStop` merupakan halte yang dilayani minimal dua rute. Seluruh individual Route dinyatakan berbeda menggunakan `AllDifferent`.
2. Halte dalam satu `StopGroup` dianggap berada dalam satu kelompok geografis.
3. Rute yang melayani seluruh halte dalam satu StopGroup dikumpulkan melalui Python saat proses ekspor. Kelompok yang dilayani minimal dua rute menjadi kandidat lokasi perpindahan berjalan kaki.
4. Agregasi multi-route StopGroup merupakan proses pengolahan data, bukan inferensi class baru oleh HermiT.
5. `NightRoute` bersifat opsional dan belum digunakan dalam implementasi saat ini.

**Keluaran ontology**

- `ontology/gasrek.owl`: ontology dalam format RDF/XML.
- `ontology/scripts/populate.py`: population CSV menjadi individu dan relasi OWL.
- `ontology/scripts/export_inferred.py`: proses reasoning dan ekspor hasil.
- `ontology/inferred/transfer_stops.csv`: 158 halte hasil inferensi TransferStop.
- `ontology/inferred/stop_groups.csv`: 883 hubungan halte-kelompok, 514 StopGroup unik, dan 115 kandidat kelompok multi-rute.
- `ontology/images/`: lima screenshot dokumentasi Protégé.

**Hasil population ontology terbaru**

| Komponen | Jumlah |
|---|---:|
| Operator | 3 |
| Route | 16 |
| Stop | 883 |
| StopGroup | 514 |
| Area | 30 |
| Fare | 18 |
| PassengerType | 6 |
| Relasi Route–Stop unik | 1,141 |
| Hasil inferensi TransferStop | 158 |
| Kandidat StopGroup multi-rute | 115 |

### 2.3 Skenario uji

- Seluruh skenario Q1–Q10 didokumentasikan dalam [`docs/test-scenarios.md`](../test-scenarios.md).
- Skenario menggunakan halte nyata dari `data/processed/stops.csv`.
- Stop ID menggunakan ID terbaru agar sesuai dengan API.
- Pengujian aplikasi dilakukan melalui website GasRek.
- Setiap skenario memiliki input, expected result, actual result, status, dan evidence screenshot.
- Pengujian website dengan MemoryGraph dibedakan dari pengujian live Neo4j.
- Pengujian chatbot dengan fallback dibedakan dari pengujian menggunakan Gemini API.

**Cakupan pengujian:**

| ID | Skenario | Komponen yang diuji |
|---|---|---|
| Q1 | Trip with one transfer | Graph + ontology |
| Q2 | Transfer stop identification | Ontology + graph |
| Q3 | Search at a normal hour | Graph + rules |
| Q4 | Fastest filter | Rules |
| Q5 | Cheapest filter | Rules |
| Q6 | After the last bus | Rules + graph |
| Q7 | Destination with no route | Rules + graph |
| Q8 | Chatbot question | Chatbot |
| Q9 | Ambiguous stop name | Chatbot |
| Q10 | Passenger fare comparison | Rules |

## 3. Checklist

### Fase 1 — Setup (20–22 Nov)

- [x] Clone repository dan membuat branch `nashwa/data`.
- [x] Instal Protégé 5.6.
- [x] Mempelajari format data di `data/README.md` dan membagikannya kepada Naura dan Fathiya.

### Fase 2 — Data (21 Nov dan pembaruan 19–22 Des)

- [x] Mengumpulkan rute Wira Wiri.
- [x] Menggabungkan data tiga operator.
- [x] Menyeragamkan nama halte dan koordinat.
- [x] Membuat Stop ID dan StopGroup.
- [x] Mempertahankan 832 Stop ID lama.
- [x] Memisahkan 51 identitas halte tambahan.
- [x] Menghasilkan total 883 Stops dan 514 StopGroups.
- [x] Membuat legacy mapping untuk 886 raw Moovit ID.
- [x] Memvalidasi keunikan Stop ID.
- [x] Memvalidasi nama route-stop dan keanggotaan StopGroup.
- [x] Memperbarui `data/README.md`.

### Fase 3 — Build Ontology (23–28 Nov dan pembaruan 19 Des)

- [x] Membuat class dan properties di Protégé.
- [x] Mengisi individual dari dataset menggunakan Owlready2.
- [x] Menyatakan seluruh individual Route berbeda.
- [x] Menjalankan HermiT.
- [x] Menghasilkan 158 TransferStop.
- [x] Mengekspor 883 mapping StopGroup.
- [x] Memperbaiki sinkronisasi nama individual Stop.
- [x] Memvalidasi hasil inferensi STP0021 sebagai TransferStop dengan relasi FD7, R1, dan SBT.
- [x] Menjalankan tiga ontology tests dan memperoleh 3 passed.
- [x] Memperbarui `ontology/README.md`.

### Fase 4 — Integrasi (28 Nov – 1 Des, pembaruan 19–22 Des)

- [x] Memastikan graph menggunakan dataset terbaru sebanyak 883 Stops.
- [x] Memastikan `transfer_stops.csv` dan `stop_groups.csv` digunakan dalam proses impor Neo4j.
- [x] Menyesuaikan test graph yang sebelumnya mengharapkan 832 Stops.
- [x] Memastikan hasil graph konsisten dengan ontology.
- [x] Menguji koneksi backend dengan Neo4j.
- [x] Memvalidasi 158 TransferStop di Neo4j.
- [x] Memvalidasi 16 Route dan 3 Operator.
- [x] Memvalidasi relationship SERVES, NEXT, dan TRANSFER.
- [x] Memvalidasi STP0021 sebagai TransferStop dengan rute FD7, R1, dan SBT.

### Fase 5 — Pengujian dan Dokumentasi (1–3 Des, pembaruan 19–22 Des)

- [x] Melengkapi `data/README.md`.
- [x] Melengkapi `ontology/README.md`.
- [x] Menyimpan lima screenshot Protégé di `ontology/images/`.
- [x] Memperbarui dokumentasi migrasi data pada README.
- [x] Menyusun skenario pengujian Q1–Q10 dalam `docs/test-scenarios.md`.
- [x] Menjalankan Q1–Q10 melalui website GasRek menggunakan MemoryGraph.
- [x] Menguji ulang Q1–Q10 menggunakan Neo4j sebagai graph backend.
- [x] Memvalidasi hasil pengujian Neo4j terhadap hasil pengujian MemoryGraph.
- [x] Mengumpulkan screenshot evidence Q1–Q10.
- [x] Memperbarui hasil aktual dan catatan pengujian di `docs/test-scenarios.md`.
- [x] Memperbarui `README.md`, `docs/architecture.md`, dan `graph/README.md`.
- [x] Menjalankan full automated test suite dengan hasil 40 passed.

### Fase 6 — Finalisasi

- [x] Memperbarui dataset dan ontology pada branch `nashwa/data`.
- [x] Commit perbaikan Trip ID.
- [x] Commit migrasi identitas halte.
- [x] Push commit TASK 01 dan TASK 02 ke GitHub.
- [x] Menyusun dokumentasi test scenarios dan evidence Q1–Q10.
- [x] Memperbarui dokumentasi arsitektur dan integrasi graph.
- [x] Memvalidasi koneksi backend dengan Neo4j.
- [x] Memastikan seluruh tautan dokumentasi dan evidence sesuai dengan struktur repository.
- [ ] Memastikan seluruh perubahan dokumentasi terbaru sudah masuk ke GitHub.
- [ ] Koordinasi dengan Naura dan Fathiya untuk konfirmasi perubahan lintas komponen.
- [ ] Final review dan penyerahan pekerjaan.

## 4. Catatan Progres dan Kendala

**Status dataset dan ontology:**

- Dataset terbaru memiliki 883 Stop dengan 883 unique Stop ID.
- Hasil `stop_groups.csv` memiliki 883 mapping dan 514 StopGroup unik.
- HermiT berhasil mengklasifikasikan 158 TransferStop.
- Terdapat 115 kandidat StopGroup multi-rute.
- STP0021 berhasil diverifikasi sebagai TransferStop dengan relasi FD7, R1, dan SBT.

**Status integrasi Neo4j:**

- Backend berhasil terkoneksi dengan Neo4j (`neo4j: true`).
- Graph backend aktif menggunakan Neo4j (`graph_backend: neo4j`).
- Sebanyak 883 Stop, 158 TransferStop, 16 Route, dan 3 Operator berhasil diimpor.
- Relationship yang berhasil diimpor: 1.201 SERVES, 1.169 NEXT, dan 394 TRANSFER.
- Hasil pengujian Q1–Q10 menggunakan Neo4j konsisten dengan pengujian MemoryGraph.
- Validasi backend health menunjukkan `neo4j: true` dan `graph_backend: neo4j`.

**Status pengujian dan automated tests:**

- Q1–Q10 telah dijalankan melalui website GasRek.
- Full automated test suite: 40 passed, 0 failed.
- Terdapat satu `StarletteDeprecationWarning` terkait penggunaan `httpx` pada Starlette TestClient. Warning tidak memengaruhi hasil pengujian.
- Chatbot masih menggunakan fallback mode (`llm: false`).
- Rules engine masih menggunakan Python fallback (`rules.engine_fallback`).

**Status dokumentasi:**

- Dokumentasi test scenarios dan evidence Q1–Q10 telah disusun.
- README utama, architecture, task sheet Nashwa, dan ontology README telah diperbarui.
- Final sinkronisasi perubahan dokumentasi ke GitHub masih perlu dilakukan.

## 5. Ketergantungan

| Butuh dari | Apa | Status |
|---|---|---|
| Naura | Koordinasi dan review perubahan backend/graph yang ikut diperbarui | Perlu konfirmasi sebelum merge |
| Naura | Review perubahan `backend/app/config.py`, `backend/app/graph_client.py`, dan graph queries | Perlu konfirmasi sebelum merge |
| Fathiya | Sinkronisasi dokumentasi jika ada perubahan integrasi frontend/rules | Jika diperlukan |
| Fathiya | Sinkronisasi dokumentasi jika ada perubahan integrasi frontend/rules | Jika diperlukan |