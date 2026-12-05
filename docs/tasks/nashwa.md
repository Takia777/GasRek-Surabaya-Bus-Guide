
# Tugas Nashwa Aulia Putri Diansyah (5025241064)

**Peran:** penanggung jawab **data**, **ontologi (Protégé)**, **skenario uji**, dan **dokumentasi akhir**.
**Batas waktu:** Jumat, 4 Desember 2026.
**Pembaruan progres:** 5 Desember 2026. Pengembangan data dan ontology telah selesai pada tingkat implementasi. Pengujian sistem terintegrasi dan finalisasi bukti pengujian masih perlu diselesaikan.

Kamu memegang "kamus" dan "bahan baku" sistem. Semua komponen lain bergantung pada data yang kamu satukan dan istilah yang kamu definisikan di ontologi.

---

## 1. Tanggung jawab

1. **Data Wira Wiri:** mengumpulkan semua rute Wira Wiri Suroboyo di seluruh Surabaya.
2. **Penggabungan data:** menyatukan data tiga operator, menyeragamkan nama halte, memberi ID, dan mengecek kesalahan.
3. **Koordinat halte:** mengisi koordinat semua halte.
4. **Ontologi:** membangun ontologi di Protégé dan menghasilkan fakta hasil inferensi.
5. **Skenario uji:** menulis dan menjalankan Q1–Q7.
6. **Dokumentasi akhir:** merapikan README dan dokumen di `docs/`.

## 2. Spesifikasi

### 2.1 Data

- Format dan kolom mengikuti [`data/README.md`](../../data/README.md), sudah final. Kalau ada kolom yang benar-benar perlu ditambah, lapor ke Naura dulu.
- Setiap halte punya `stop_id` unik (format `STP0001`) dan, kalau ada, `group_id` untuk halte yang berada di lokasi sama tapi namanya berbeda (misalnya sisi A/B jalan, atau nama berbeda antar-rute).
- Simpan data mentah per sumber di `data/raw/<operator>/`, data bersih di `data/processed/`.
- Tulis sumber dan tanggal pengambilan untuk setiap rute.
- **Wira Wiri punya rute paling banyak.** Kalau terlalu berat, minta bantuan untuk sebagian rute FD di check-in Minggu 22 Nov.

**Ringkasan dataset saat ini:**

| Item | Jumlah |
|---|---:|
| Operators | 3 |
| Routes | 16 |
| Route directions | 32 |
| Stops | 832 |
| Stop visits in `route_stops.csv` | 1,201 |
| StopGroups | 514 |
| Scheduled trips | 1,870 |
| Stop times | 72,756 |
| Kecamatan covered | 29 of 31, plus Terminal Purabaya in Waru, Sidoarjo |

**Pengecekan data wajib:**
- tidak ada `stop_id` ganda,
- setiap rute punya dua arah (kalau satu arah tidak tersedia, tulis alasannya di catatan),
- urutan halte tidak loncat atau terulang tanpa alasan,
- setiap halte punya koordinat, atau ditandai "cek manual",
- koordinat masuk akal: berada di Surabaya dan dekat dengan halte sebelum dan sesudahnya.

### 2.2 Ontologi

**Kelas minimal**

| Kelas | Keterangan |
| --- | --- |
| `Operator` | Suroboyo Bus, Wira Wiri, Trans Semanggi |
| `Route` | Satu rute bus |
| `Stop` | Satu halte |
| `StopGroup` | Kumpulan halte di lokasi yang sama |
| `TransferStop` | Halte tempat pindah bus (**hasil inferensi**) |
| `Area` | Kecamatan atau wilayah |
| `PassengerType` | Umum, pelajar, lansia, anak, disabilitas, veteran |
| `Fare` | Tarif per operator dan jenis penumpang |

**Properti minimal**

- Objek: `operatedBy`, `servesStop`, `isServedBy` (kebalikan `servesStop`), `partOfGroup`, `hasStop` (kebalikan `partOfGroup`), `locatedIn`, `hasFare`, `forPassengerType`.
- Data: `name`, `latitude`, `longitude`, `firstDeparture`, `lastDeparture`, `headwayMinutes`, `fareAmount`.

**Inferensi yang harus terlihat hasilnya**

1. `TransferStop` ≡ halte yang dilayani **minimal 2 rute**. Supaya reasoner bisa menghitung "minimal 2", semua individu rute harus dinyatakan **berbeda** (`AllDifferent` / *Different Individuals*).
2. Halte dalam satu `StopGroup` dianggap satu lokasi untuk perpindahan. Hubungan anggota kelompok berasal dari dataset.
3. Rute yang melayani seluruh halte dalam satu StopGroup dikumpulkan melalui Python saat proses ekspor. Kelompok yang dilayani minimal dua rute menjadi kandidat lokasi perpindahan berjalan kaki. Proses ini merupakan agregasi data, bukan inferensi class baru oleh HermiT.
4. (Opsional) Rute yang beroperasi sampai malam, misalnya `lastDeparture` ≥ 21.00, menjadi `NightRoute`. Fitur ini tidak digunakan dalam implementasi saat ini.

**Keluaran**

- File ontologi di `ontology/gasrek.owl` (format RDF/XML).
- Skrip population di `ontology/scripts/populate.py` untuk mengubah CSV menjadi individu dan hubungan dalam OWL.
- Skrip reasoning dan ekspor di `ontology/scripts/export_inferred.py`.
- `ontology/inferred/transfer_stops.csv`: 158 halte hasil inferensi `TransferStop`.
- `ontology/inferred/stop_groups.csv`: 832 hubungan halte-kelompok, 514 StopGroup unik, dan 115 kandidat kelompok multi-rute.
- Tangkapan layar hierarki kelas dan hasil reasoner untuk presentasi.

**Hasil population ontology pada dataset saat ini**

| Komponen | Jumlah |
| --- | ---: |
| Operator | 3 |
| Route | 16 |
| Stop | 832 |
| StopGroup | 514 |
| Area | 30 |
| Fare | 18 |
| PassengerType | 6 |
| Relasi Route–Stop unik | 1.090 |
| Named individuals | 1.419 |
| Hasil inferensi TransferStop | 158 |

### 2.3 Skenario uji

- Tulis Q1–Q7 di [`docs/test-scenarios.md`](../test-scenarios.md) dengan **halte nyata** dari data, jam masukan, dan hasil yang diharapkan.
- Gunakan ID halte dari `data/processed/stops.csv` agar input sesuai dengan API.
- Jalankan bersama Naura saat integrasi dan catat hasilnya: lulus, gagal, atau lulus dengan catatan.
- Simpan tangkapan layar hasil pengujian sebagai bukti.

## 3. Checklist

### Fase 1 — Setup (20–22 Nov)
- [x] Clone repo lewat GitHub Desktop, buat branch `nashwa/data`
- [x] Instal Protégé 5.6
- [x] Baca format data di `data/README.md` dan bagikan ke Naura dan Fathiya sebelum mereka mulai mengumpulkan data

### Fase 2 — Data (selesai 21 Nov)
Dataset sudah lengkap di `data/processed/` (lihat `data/README.md`). Tidak ada lagi yang perlu dikumpulkan.
- [x] Kumpulkan semua rute Wira Wiri, dua arah, dengan jam dan headway
- [x] Terima data Suroboyo Bus (Naura) dan Trans Semanggi (Fathiya)
- [x] Gabungkan, seragamkan nama, beri `stop_id` dan `group_id`
- [x] Isi koordinat halte (OpenStreetMap, lalu cek manual yang tidak ketemu)
- [x] Jalankan pengecekan data wajib
- [x] Unggah `data/processed/` paling lambat Selasa 24 Nov

### Fase 3 — Build (23–28 Nov)
- [x] Buat kelas dan properti di Protégé
- [x] Isi individu dari data menggunakan skrip Owlready2
- [x] Nyatakan semua rute sebagai individu berbeda
- [x] Jalankan reasoner (HermiT), pastikan `TransferStop` terisi otomatis
- [x] Ekspor hasil inferensi ke `ontology/inferred/`, serahkan ke Naura paling lambat Kamis 26 Nov
- [x] Tulis `docs/test-scenarios.md` dengan halte nyata dan expected result

### Fase 4 — Integrasi (28 Nov – 1 Des)
- [ ] Cek hasil graf sesuai hasil ontologi (jumlah halte penghubung sama)
- [ ] Pastikan `transfer_stops.csv` dan `stop_groups.csv` digunakan oleh proses impor Neo4j
- [ ] Perbaiki data yang ketahuan salah saat integrasi

### Fase 5 — Uji dan dokumentasi (1–3 Des)
- [ ] Jalankan Q1–Q7 pada sistem terintegrasi, catat hasil dan tangkapan layar
- [x] Lengkapi `data/README.md`: sumber, jumlah rute dan halte, keterbatasan data
- [x] Lengkapi `ontology/README.md`: kelas, properties, contoh inferensi dan proses population
- [x] Rapikan README utama dan penjelasan arsitektur ontology
- [ ] Simpan tangkapan layar hierarki kelas, hasil HermiT dan pengujian

### Fase 6 — Final (4 Des)
- [ ] Cek ulang semua dokumen dan tautan di repo
- [ ] Pastikan hasil pengujian dan bukti integrasi tersedia di repo

## 4. Definisi selesai

- `data/processed/` lengkap untuk tiga operator dan lolos semua pengecekan.
- Reasoner menghasilkan daftar halte penghubung tanpa diketik manual, dan daftar itu dipakai di graf.
- Q1–Q7 sudah dijalankan dan hasilnya tercatat.

## 5. Ketergantungan

| Butuh dari | Apa | Kapan |
| --- | --- | --- |
| — | Data tiga operator | Sudah tersedia (21 Nov) |
| Naura | Sistem terintegrasi untuk menjalankan Q1–Q7 | Perlu konfirmasi |
| Naura | Neo4j menggunakan hasil ekspor ontology | Perlu konfirmasi |
