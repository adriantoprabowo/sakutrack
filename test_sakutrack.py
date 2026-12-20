import pandas as pd
from categorizer import detect_category
from database import import_csv_dataframe, init_db


def test_detect_category_basic():
    assert detect_category("Makan nasi warteg") == "Makan"
    assert detect_category("Isi bensin pertalite") == "Transportasi"
    assert detect_category("Beli paket data 50GB") == "Pulsa & Internet"
    assert detect_category("Fotokopi modul kuliah") == "Kuliah"
    assert detect_category("Nonton bioskop") == "Hiburan"


def test_import_csv_invalid_columns():
    init_db()
    bad_df = pd.DataFrame({"tgl": ["2026-11-01"], "harga": [10000]})
    ok, msg, count = import_csv_dataframe(bad_df)
    assert ok is False
    assert count == 0
    assert "Kolom wajib" in msg


def test_import_csv_invalid_nominal():
    init_db()
    bad_df = pd.DataFrame(
        {"tanggal": ["2026-11-01"], "nominal": ["abc"], "keterangan": ["Tes"]}
    )
    ok, msg, count = import_csv_dataframe(bad_df)
    assert ok is False
    assert count == 0
