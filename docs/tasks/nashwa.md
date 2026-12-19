# Tugas Nashwa Aulia Putri Diansyah (5025241064)

**Peran:** penanggung jawab **data**, **ontologi (Protégé)**, **skenario uji**, dan **dokumentasi akhir**.

**Batas waktu awal:** Jumat, 4 Desember 2026.

**Pembaruan progres:** 19 Desember 2026. Pengembangan dataset dan ontology telah diperbarui dan berhasil divalidasi secara lokal. Pengujian sistem terintegrasi Q1–Q7 dan sinkronisasi graph masih perlu diselesaikan bersama Naura.

Kamu memegang "kamus" dan "bahan baku" sistem. Semua komponen lain bergantung pada data yang kamu satukan dan istilah yang kamu definisikan di ontologi.

---

## 1. Tanggung jawab

1. **Data Wira Wiri:** mengumpulkan semua rute Wira Wiri Suroboyo di seluruh Surabaya.
2. **Penggabungan data:** menyatukan data tiga operator, menyeragamkan nama halte, memberi ID, dan mengecek kesalahan.
3. **Koordinat halte:** mengisi dan memvalidasi koordinat semua halte.
4. **Ontologi:** membangun ontologi di Protégé dan menghasilkan fakta hasil inferensi.
5. **Skenario uji:** menulis dan menjalankan Q1–Q7.
6. **Dokumentasi akhir:** merapikan README dan dokumen di `docs/`.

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

- Q1–Q7 ditulis dalam [`docs/test-scenarios.md`](../test-scenarios.md).
- Gunakan halte nyata dari `data/processed/stops.csv`.
- Gunakan Stop ID terbaru agar sesuai dengan API.
- Jalankan pengujian bersama Naura setelah integrasi.
- Catat hasil aktual, expected result, status, dan screenshot.
- Pengujian sistem terintegrasi belum dinyatakan selesai.

## 3. Checklist

### Fase 1 — Setup (20–22 Nov)

- [x] Clone repository dan membuat branch `nashwa/data`.
- [x] Instal Protégé 5.6.
- [x] Mempelajari format data di `data/README.md` dan membagikannya kepada Naura dan Fathiya.

### Fase 2 — Data (21 Nov dan pembaruan 19 Des)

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
- [x] Menjalankan tiga ontology tests dan memperoleh 3 passed.
- [x] Memperbarui `ontology/README.md`.

### Fase 4 — Integrasi (28 Nov – 1 Des, tindak lanjut 19 Des)

- [ ] Memastikan graph menggunakan dataset terbaru sebanyak 883 Stops.
- [ ] Memastikan `transfer_stops.csv` dan `stop_groups.csv` digunakan dalam proses impor Neo4j.
- [ ] Menyesuaikan test graph yang masih mengharapkan 832 Stops.
- [ ] Memastikan hasil graph konsisten dengan ontology.
- [ ] Memeriksa hasil integrasi bersama Naura.

### Fase 5 — Pengujian dan Dokumentasi (1–3 Des, pembaruan 19 Des)

- [x] Melengkapi `data/README.md`.
- [x] Melengkapi `ontology/README.md`.
- [x] Menyimpan lima screenshot Protégé di `ontology/images/`.
- [x] Memperbarui dokumentasi migrasi data pada README.
- [ ] Menjalankan Q1–Q7 pada sistem terintegrasi.
- [ ] Mencatat expected result dan actual result.
- [ ] Menyimpan screenshot hasil Q1–Q7.
- [ ] Menyelesaikan dokumentasi bukti pengujian.

**Hasil automated test terbaru:**

```text
Ontology tests: 3 passed
Full test suite: 39 passed, 1 failed
```

Kegagalan yang masih tercatat:

`tests/graph/test_graph.py::test_dataset_loaded`

Penyebab: test graph masih mengharapkan 832 Stops, sedangkan dataset terbaru berisi 883 Stops. Penyesuaian ini menunggu koordinasi dengan pemilik komponen graph.

### Fase 6 — Finalisasi

- [x] Memperbarui dataset dan ontology pada branch `nashwa/data`.
- [x] Commit perbaikan Trip ID.
- [x] Commit migrasi identitas halte.
- [x] Push commit TASK 01 dan TASK 02 ke GitHub.
- [ ] Memastikan seluruh tautan dokumentasi berfungsi.
- [ ] Menyelesaikan Q1–Q7.
- [ ] Menyelesaikan integrasi graph.
- [ ] Memastikan bukti pengujian tersedia di repository.
- [ ] Final review dan penyerahan pekerjaan.

## 4. Definisi Selesai

- Dataset tiga operator lengkap dan tervalidasi.
- Seluruh 832 Stop ID lama mempertahankan identitasnya.
- Sebanyak 51 identitas halte baru terpisah dengan benar.
- Ontology berhasil dipopulasi dan diklasifikasi HermiT.
- Daftar TransferStop dan StopGroup tersedia untuk integrasi graph.
- Q1–Q7 telah dijalankan dan hasilnya tercatat.
- Sistem terintegrasi telah divalidasi bersama pemilik komponen terkait.
- Dokumentasi dan bukti pengujian tersedia di repository.

## 5. Ketergantungan

| Butuh dari | Apa | Status |
|---|---|---|
| Naura | Sistem graph terbaru untuk integrasi 883 Stops | Menunggu koordinasi |
| Naura | Penyesuaian graph dan test dataset 883 Stops | Menunggu koordinasi |
| Naura | Konfirmasi penggunaan ekspor ontology di Neo4j | Menunggu konfirmasi |
| Naura | Sistem terintegrasi untuk menjalankan Q1–Q7 | Menunggu konfirmasi |
| Fathiya | Sinkronisasi dokumentasi jika ada perubahan integrasi frontend/rules | Jika diperlukan |
