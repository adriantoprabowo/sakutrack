KEYWORDS = {
    "Makan": [
        "makan", "warteg", "nasi", "ayam", "soto", "bakso", "mie", "kopi",
        "es teh", "minum", "sarapan", "malam", "siang", "padang", "geprek",
        "snack", "roti", "jajan"
    ],
    "Transportasi": [
        "bensin", "pertalite", "pertamax", "motor", "ojek", "gojek", "grab",
        "maxim", "krl", "mrt", "transjakarta", "tj", "parkir", "bus", "tol",
        "servis"
    ],
    "Pulsa & Internet": [
        "pulsa", "kuota", "internet", "paket data", "wifi", "telkomsel",
        "indosat", "xl", "tri", "by.u", "smartfren"
    ],
    "Kuliah": [
        "kuliah", "buku", "tugas", "modul", "fotokopi", "print", "jilid",
        "pulpen", "ukt", "spp", "kursus", "seminar", "kampus", "atk"
    ],
    "Hiburan": [
        "bioskop", "nonton", "game", "top up", "spotify", "netflix",
        "konser", "jalan", "wisata", "nongkrong", "hobi", "cinema"
    ],
}

CATEGORIES = [
    "Makan",
    "Transportasi",
    "Pulsa & Internet",
    "Kuliah",
    "Hiburan",
    "Lainnya",
]

import re
def detect_category(description: str) -> str:
    if not description:
        return "Lainnya"
    text = str(description).lower().strip()
    for category, words in KEYWORDS.items():
        for word in words:
            # Cocokkan sebagai kata/frasa utuh, bukan potongan kata lain
            if re.search(rf"\b{re.escape(word)}\b", text):
                return category
    return "Lainnya"
