# SakuTrack

**Saku terpantau, keuangan terkendali.**

Dashboard web analisis pengeluaran mahasiswa berbasis **Python**, **Streamlit**, **SQLite**, **Pandas**, dan **Plotly**. Dibangun oleh **Kelompok 12 (IF701)** — Program Studi Informatika PJJ S1, Universitas Siber Asia.

---

## Fitur Utama

- **Input Transaksi Manual & Unggah CSV** dengan penyimpanan lokal SQLite (`sakutrack.db`)
- **Validasi CSV** (menolak kolom kurang, format tanggal salah, atau nominal non-numerik/negatif)
- **Kategorisasi Otomatis (Rule-Based)** dengan regex word-boundary ke 6 kategori: *Makan, Transportasi, Pulsa & Internet, Kuliah, Hiburan, Lainnya*
- **Ringkasan & KPI Bulanan** (Total Pengeluaran, Batas Anggaran, Sisa Anggaran, Proyeksi Akhir Bulan)
- **Peringatan Anggaran Dinamis** di ambang **80%** (Waspada) dan **100%** (Bahaya/Over Budget)
- **Visualisasi Interaktif Plotly** (Grafik Tren Harian & Proporsi Kategori Donut)
- **Ekspor CSV & Hapus Transaksi** langsung dari dashboard

---

## Struktur Proyek

```text
sakutrack/
├── app.py                    # Aplikasi utama Streamlit (UI & grafik)
├── database.py               # Skema SQLite, CRUD, dan impor CSV
├── categorizer.py            # Logika kategorisasi otomatis (rule-based)
├── requirements.txt          # Daftar pustaka Python
├── sample_data.csv           # 100 baris CSV valid untuk uji coba
├── sample_data_invalid.csv   # CSV salah format untuk uji validasi error
├── test_sakutrack.py         # Pengujian otomatis dengan pytest
└── README.md
