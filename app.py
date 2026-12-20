import calendar
from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st

from categorizer import CATEGORIES, detect_category
from database import (
    add_transaction,
    delete_transaction,
    get_all_transactions,
    get_budget,
    import_csv_dataframe,
    init_db,
    seed_dummy_data,
    set_budget,
)

# ------------------------------------------------------------------
# SETUP HALAMAN & DATABASE
# ------------------------------------------------------------------
st.set_page_config(
    page_title="SakuTrack — Dashboard Pengeluaran Mahasiswa",
    layout="wide",
)
init_db()
seed_dummy_data()

# CSS Monokrom ringan selaras dengan wireframe
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    .alert-box {
        border: 2px solid #18181b;
        padding: 12px 16px;
        margin-bottom: 1rem;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 13px;
    }
    .alert-normal { background-color: #ffffff; border-style: solid; }
    .alert-80 { background-color: #f4f4f5; border-style: dashed; }
    .alert-100 { background-color: #e4e4e7; border-style: double; border-width: 4px; font-weight: 600; }
    .kpi-card {
        border: 1px solid #18181b;
        padding: 12px 14px;
        background: #ffffff;
        box-shadow: 2px 2px 0px #18181b;
    }
    .kpi-label { font-family: monospace; font-size: 11px; color: #71717a; text-transform: uppercase; font-weight: 700; }
    .kpi-value { font-family: monospace; font-size: 20px; font-weight: 800; color: #18181b; margin-top: 4px; }
    .kpi-sub { font-family: monospace; font-size: 11px; color: #71717a; margin-top: 2px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_rp(val: float) -> str:
    return f"Rp {int(round(val)):,}".replace(",", ".")


# ------------------------------------------------------------------
# HEADER
# ------------------------------------------------------------------
st.title("SAKUTRACK")
st.caption("Saku terpantau, keuangan terkendali — Kelompok 12 | IF701 UNSIA")
st.divider()

# ------------------------------------------------------------------
# SIDEBAR: ANGGARAN & SIMULASI
# ------------------------------------------------------------------
with st.sidebar:
    st.subheader("PENGATURAN ANGGARAN")
    current_budget = get_budget()
    new_budget = st.number_input(
        "Batas Anggaran Bulanan (Rp)",
        min_value=100000,
        step=50000,
        value=current_budget,
    )
    if st.button("TERAPKAN BATAS", use_container_width=True):
        set_budget(new_budget)
        st.success(f"Batas diperbarui ke {fmt_rp(new_budget)}")
        st.rerun()

    st.divider()
    st.subheader("INFORMASI PROYEK")
    st.markdown(
        """
        - **Teknologi:** Streamlit + Plotly
        - **Database:** SQLite (`sakutrack.db`)
        - **Kategorisasi:** Rule-based kata kunci
        - **Kelompok:** 12 | IF701 UNSIA
        """
    )

# ------------------------------------------------------------------
# FILTER WAKTU
# ------------------------------------------------------------------
df_all = get_all_transactions()

fcol1, fcol2, fcol3 = st.columns([2, 1, 1])
with fcol1:
    preset = st.radio(
        "RENTANG WAKTU",
        ["Bulan Ini", "Bulan Lalu", "30 Hari Terakhir", "Semua"],
        horizontal=True,
    )
with fcol2:
    month_names = list(calendar.month_name)[1:]
    sel_month = st.selectbox("Bulan (jika spesifik)", month_names, index=10)
with fcol3:
    sel_year = st.selectbox("Tahun", [2026, 2025], index=0)

today = date.today()
df_filtered = df_all.copy()

if not df_filtered.empty:
    if preset == "Bulan Ini":
        df_filtered = df_filtered[
            (df_filtered["tanggal"].dt.month == today.month)
            & (df_filtered["tanggal"].dt.year == today.year)
        ]
    elif preset == "Bulan Lalu":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        df_filtered = df_filtered[
            (df_filtered["tanggal"].dt.month == last_prev.month)
            & (df_filtered["tanggal"].dt.year == last_prev.year)
        ]
    elif preset == "30 Hari Terakhir":
        cutoff = pd.Timestamp(today - timedelta(days=30))
        df_filtered = df_filtered[df_filtered["tanggal"] >= cutoff]

    # Jika filter "Bulan Ini" kosong (misal saat demo pakai data Nov 2026), fallback tampilkan Bulan/Tahun pilihan
    if df_filtered.empty and preset in ("Bulan Ini", "Bulan Lalu"):
        m_idx = month_names.index(sel_month) + 1
        df_filtered = df_all[
            (df_all["tanggal"].dt.month == m_idx)
            & (df_all["tanggal"].dt.year == sel_year)
        ]

# ------------------------------------------------------------------
# PERHITUNGAN KPI, ALERT 80%/100%, & PROYEKSI
# ------------------------------------------------------------------
budget = get_budget()
total_spent = int(df_filtered["nominal"].sum()) if not df_filtered.empty else 0
tx_count = len(df_filtered)
remaining = budget - total_spent
pct = (total_spent / budget * 100) if budget > 0 else 0

# Proyeksi akhir bulan sederhana: rata-rata harian * jumlah hari di bulan tsb
if not df_filtered.empty:
    unique_days = max(df_filtered["tanggal"].dt.date.nunique(), 1)
    daily_avg = total_spent / unique_days
    days_in_month = calendar.monthrange(
        int(df_filtered["tanggal"].dt.year.iloc[0]),
        int(df_filtered["tanggal"].dt.month.iloc[0]),
    )[1]
    projection = daily_avg * days_in_month
else:
    daily_avg = 0
    projection = 0

if pct >= 100:
    alert_cls, status_txt = "alert-100", f"BAHAYA ({pct:.0f}% OVER BUDGET)"
    msg = f"Total pengeluaran ({fmt_rp(total_spent)}) melampaui batas anggaran {fmt_rp(budget)}. Defisit sebesar {fmt_rp(abs(remaining))}."
elif pct >= 80:
    alert_cls, status_txt = "alert-80", f"WASPADA ({pct:.0f}% TERPAKAI)"
    msg = f"Pengeluaran ({fmt_rp(total_spent)}) telah melewati ambang aman 80% dari anggaran {fmt_rp(budget)}. Sisa {fmt_rp(remaining)}."
else:
    alert_cls, status_txt = "alert-normal", f"NORMAL ({pct:.0f}% TERPAKAI)"
    msg = f"Pengeluaran ({fmt_rp(total_spent)}) masih dalam batas aman dari anggaran {fmt_rp(budget)}. Sisa {fmt_rp(remaining)}."

st.markdown(
    f"""
    <div class="alert-box {alert_cls}">
        <strong>STATUS ANGGARAN: {status_txt}</strong><br/>
        {msg}<br/>
        <span style="font-size:11px; color:#52525b;">
            LAJU HARIAN: {fmt_rp(daily_avg)}/HARI | PROYEKSI AKHIR BULAN: {fmt_rp(projection)}
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Total Pengeluaran</div>'
    f'<div class="kpi-value">{fmt_rp(total_spent)}</div>'
    f'<div class="kpi-sub">{tx_count} transaksi</div></div>',
    unsafe_allow_html=True,
)
k2.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Batas Anggaran</div>'
    f'<div class="kpi-value">{fmt_rp(budget)}</div>'
    f'<div class="kpi-sub">Alokasi aktif</div></div>',
    unsafe_allow_html=True,
)
k3.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Sisa Anggaran</div>'
    f'<div class="kpi-value">{fmt_rp(remaining)}</div>'
    f'<div class="kpi-sub">{max(100 - pct, 0):.0f}% sisa aman</div></div>',
    unsafe_allow_html=True,
)
k4.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Proyeksi Akhir</div>'
    f'<div class="kpi-value">{fmt_rp(projection)}</div>'
    f'<div class="kpi-sub">Estimasi linear</div></div>',
    unsafe_allow_html=True,
)

st.write("")

# ------------------------------------------------------------------
# GRAFIK PLOTLY (MONOKROM)
# ------------------------------------------------------------------
c1, c2 = st.columns(2)
with c1:
    st.subheader("Tren Pengeluaran Harian")
    if not df_filtered.empty:
        daily = (
            df_filtered.groupby(df_filtered["tanggal"].dt.strftime("%Y-%m-%d"))["nominal"]
            .sum()
            .reset_index()
            .rename(columns={"tanggal": "Tanggal", "nominal": "Nominal"})
        )
        fig_line = px.line(
            daily, x="Tanggal", y="Nominal", markers=True, color_discrete_sequence=["#18181b"]
        )
        fig_line.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="#ffffff",
            plot_bgcolor="#f4f4f5",
            height=260,
        )
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("Belum ada data pada rentang waktu ini.")

with c2:
    st.subheader("Proporsi Kategori")
    if not df_filtered.empty:
        cat_sum = (
            df_filtered.groupby("kategori")["nominal"]
            .sum()
            .reset_index()
            .sort_values("nominal", ascending=False)
        )
        fig_donut = px.pie(
            cat_sum,
            names="kategori",
            values="nominal",
            hole=0.55,
            color_discrete_sequence=["#18181b", "#52525b", "#71717a", "#a1a1aa", "#d4d4d8", "#e4e4e7"],
        )
        fig_donut.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=260)
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("Belum ada data kategori untuk ditampilkan.")

# ------------------------------------------------------------------
# 3 TAB UTAMA (SESUAI WIREFRAME)
# ------------------------------------------------------------------
tab1, tab2, tab3 = st.tabs(
    ["TAB 1: RIWAYAT TRANSAKSI", "TAB 2: TAMBAH MANUAL", "TAB 3: UNGGAH CSV"]
)

with tab1:
    s1, s2 = st.columns([2, 1])
    with s1:
        keyword = st.text_input("Cari keterangan transaksi", placeholder="Contoh: bensin, warteg...")
    with s2:
        cat_filter = st.selectbox("Filter Kategori", ["Semua"] + CATEGORIES)

    table_df = df_filtered.copy()
    if not table_df.empty:
        if keyword:
            table_df = table_df[
                table_df["keterangan"].str.contains(keyword, case=False, na=False)
            ]
        if cat_filter != "Semua":
            table_df = table_df[table_df["kategori"] == cat_filter]

        display_df = table_df.copy()
        display_df["tanggal"] = display_df["tanggal"].dt.strftime("%Y-%m-%d")
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        csv_export = display_df[["tanggal", "nominal", "keterangan", "kategori"]].to_csv(index=False)
        ec1, ec2 = st.columns([1, 2])
        with ec1:
            st.download_button(
                "EKSPOR CSV",
                data=csv_export,
                file_name="sakutrack_export.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with ec2:
            if not display_df.empty:
                del_id = st.number_input("Hapus transaksi berdasarkan ID", min_value=1, step=1, value=int(display_df["id"].iloc[0]))
                if st.button("HAPUS ID TERPILIH"):
                    delete_transaction(int(del_id))
                    st.success(f"Transaksi ID {del_id} dihapus.")
                    st.rerun()
    else:
        st.info("Tidak ada transaksi yang cocok.")

with tab2:
    st.subheader("Formulir Catat Pengeluaran Manual")
    with st.form("form_manual", clear_on_submit=True):
        tgl_input = st.date_input("Tanggal Transaksi", value=date.today())
        nom_input = st.number_input("Nominal (Rupiah)", min_value=1, step=1000, value=25000)
        ket_input = st.text_input("Keterangan Transaksi", placeholder="Contoh: Beli pulsa darurat di konter")
        suggested = detect_category(ket_input) if ket_input else "Lainnya"
        kat_input = st.selectbox(
            "Kategori (kosongkan/biarkan default untuk deteksi otomatis)",
            ["(Otomatis)"] + CATEGORIES,
            index=0,
        )
        submitted = st.form_submit_button("SIMPAN TRANSAKSI", use_container_width=True)
        if submitted:
            if not ket_input.strip():
                st.error("Keterangan transaksi wajib diisi.")
            else:
                final_cat = None if kat_input == "(Otomatis)" else kat_input
                add_transaction(tgl_input.strftime("%Y-%m-%d"), int(nom_input), ket_input, final_cat)
                st.success(f"Tersimpan! Kategori: {final_cat or detect_category(ket_input)}")
                st.rerun()

with tab3:
    st.subheader("Unggah Berkas CSV Massal")
    st.caption("Format kolom wajib: `tanggal, nominal, keterangan` (tanggal: YYYY-MM-DD, nominal: angka positif).")
    uploaded = st.file_uploader("Pilih berkas CSV (.csv)", type=["csv"])
    if uploaded is not None:
        try:
            df_csv = pd.read_csv(uploaded)
            st.write("Pratinjau data:")
            st.dataframe(df_csv.head(10), use_container_width=True, hide_index=True)
            if st.button("IMPOR KE DATABASE", use_container_width=True):
                ok, msg, count = import_csv_dataframe(df_csv)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(f"Gagal impor: {msg}")
        except Exception as e:
            st.error(f"Berkas CSV tidak bisa dibaca: {e}")

    st.markdown("**Contoh format CSV valid:**")
    st.code(
        "tanggal,nominal,keterangan\n"
        "2026-11-01,25000,Makan soto ayam\n"
        "2026-11-02,15000,Bensin Pertalite\n"
        "2026-11-03,50000,Beli buku tulis & pulpen",
        language="csv",
    )
