import sqlite3
from pathlib import Path
import pandas as pd
from categorizer import detect_category

DB_PATH = Path("sakutrack.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tanggal TEXT NOT NULL,
                nominal INTEGER NOT NULL,
                keterangan TEXT NOT NULL,
                kategori TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('budget', '1500000')"
        )
        conn.commit()


def get_budget() -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'budget'"
        ).fetchone()
        return int(row["value"]) if row else 1500000


def set_budget(amount: int):
    with get_connection() as conn:
        conn.execute(
            "UPDATE settings SET value = ? WHERE key = 'budget'", (str(int(amount)),)
        )
        conn.commit()


def add_transaction(tanggal: str, nominal: int, keterangan: str, kategori: str = None):
    if not kategori:
        kategori = detect_category(keterangan)
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO transactions (tanggal, nominal, keterangan, kategori)
            VALUES (?, ?, ?, ?)
            """,
            (tanggal, int(nominal), keterangan.strip(), kategori),
        )
        conn.commit()


def delete_transaction(tx_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (int(tx_id),))
        conn.commit()


def get_all_transactions() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT id, tanggal, keterangan, kategori, nominal FROM transactions ORDER BY tanggal DESC, id DESC",
            conn,
        )
    if not df.empty:
        df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    return df


def import_csv_dataframe(df: pd.DataFrame) -> tuple[bool, str, int]:
    required_cols = {"tanggal", "nominal", "keterangan"}
    df_cols = {c.strip().lower() for c in df.columns}
    if not required_cols.issubset(df_cols):
        missing = required_cols - df_cols
        return False, f"Kolom wajib tidak ditemukan: {', '.join(sorted(missing))}", 0

    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    # Validasi tanggal & nominal
    parsed_dates = pd.to_datetime(df["tanggal"], errors="coerce")
    if parsed_dates.isna().any():
        return False, "Format kolom 'tanggal' ada yang tidak valid (gunakan YYYY-MM-DD).", 0

    parsed_nominal = pd.to_numeric(df["nominal"], errors="coerce")
    if parsed_nominal.isna().any() or (parsed_nominal <= 0).any():
        return False, "Kolom 'nominal' harus berupa angka bulat positif (> 0).", 0

    rows = []
    for idx, row in df.iterrows():
        tgl = parsed_dates.iloc[idx].strftime("%Y-%m-%d")
        nom = int(parsed_nominal.iloc[idx])
        ket = str(row["keterangan"]).strip()
        kat = str(row["kategori"]).strip() if "kategori" in df.columns and pd.notna(row["kategori"]) else detect_category(ket)
        rows.append((tgl, nom, ket, kat))

    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO transactions (tanggal, nominal, keterangan, kategori)
            VALUES (?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()

    return True, f"Berhasil mengimpor {len(rows)} transaksi ke database.", len(rows)


def seed_dummy_data():
    """Mengisi data awal contoh bila database masih kosong."""
    df = get_all_transactions()
    if not df.empty:
        return
    samples = [
        ("2026-11-01", 25000, "Makan siang nasi warteg & es teh"),
        ("2026-11-02", 35000, "Isi bensin motor Pertalite"),
        ("2026-11-03", 85000, "Paket internet bulanan 50GB"),
        ("2026-11-04", 22000, "Fotokopi modul kuliah & jilid"),
        ("2026-11-05", 60000, "Nonton bioskop weekend"),
        ("2026-11-06", 20000, "Sarapan bubur ayam"),
        ("2026-11-07", 15000, "Ojek online ke kampus"),
        ("2026-11-08", 50000, "Beli buku tulis & pulpen"),
        ("2026-11-10", 30000, "Makan malam ayam geprek"),
        ("2026-11-12", 100000, "Bayar listrik kos"),
    ]
    for tgl, nom, ket in samples:
        add_transaction(tgl, nom, ket)
