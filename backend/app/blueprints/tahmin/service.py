"""Otomobil fiyat tahmini.

Model AracTahmin projesinde eğitildi (https://github.com/RdvnUmt/AracTahmin,
otobul_model.py). Burada yalnızca yükleniyor: OtoBul ilanındaki alanlar,
modelin eğitildiği arabam.com verisindeki değerlere çevrilip modele veriliyor.
"""

from functools import lru_cache
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "otobul_fiyat.joblib"


class TahminHatasi(ValueError):
    """İstekteki veriyle tahmin yapılamadığında."""


@lru_cache(maxsize=1)
def load_model():
    import joblib  # ağır paketler yalnızca ilk tahminde yüklenir
    return joblib.load(MODEL_PATH)


# OtoBul formundaki seçenek -> modelin eğitim verisindeki değer
YAKIT = {"benzin": "Benzin", "dizel": "Dizel", "lpg": "LPG & Benzin",
         "lpg & benzin": "LPG & Benzin", "hibrit": "Hibrit", "elektrik": "Elektrik"}
VITES = {"düz": "Düz", "manuel": "Düz", "otomatik": "Otomatik", "yarı otomatik": "Yarı Otomatik"}
KASA = {"sedan": "Sedan", "hatchback": "Hatchback/5", "station": "Station wagon",
        "station wagon": "Station wagon", "coupe": "Coupe", "mpv": "MPV", "suv": "Diğer"}
CEKIS = {"önden çekiş": "Önden Çekiş", "arkadan çekiş": "Arkadan İtiş",
         "arkadan itiş": "Arkadan İtiş", "4x4": "4x4"}
MARKA_ESANLAM = {"mercedes": "Mercedes - Benz", "mercedes-benz": "Mercedes - Benz",
                 "mercedes benz": "Mercedes - Benz", "tofas": "Tofaş", "citroën": "Citroen",
                 "vw": "Volkswagen"}


def _lower(value):
    """Büyük-küçük harf ve i/ı/İ/I farkını yok sayarak karşılaştırma için."""
    text = str(value or "").strip()
    for ch in ("İ", "I", "ı"):
        text = text.replace(ch, "i")
    return text.lower()


for _table in (YAKIT, VITES, KASA, CEKIS, MARKA_ESANLAM):
    for _key in list(_table):
        _table[_lower(_key)] = _table.pop(_key)


def _number(data, key, label):
    try:
        value = float(data.get(key))
    except (TypeError, ValueError):
        raise TahminHatasi(f"{label} sayı olmalı")
    if value < 0:
        raise TahminHatasi(f"{label} negatif olamaz")
    return value


def _brand(name, known):
    text = _lower(name)
    if text in MARKA_ESANLAM:
        return MARKA_ESANLAM[text]
    for brand in known:
        if _lower(brand) == text:
            return brand
    raise TahminHatasi(
        f"'{name}' markası için tahmin yapılamıyor. Model şu markaları biliyor: "
        + ", ".join(known))


def to_features(data, meta):
    """OtoBul ilan alanlarını modelin girdi satırına çevirir."""
    year = _number(data, "model_yili", "Model yılı")
    if not 1970 <= year <= meta["referans_yili"] + 1:
        raise TahminHatasi("Model yılı geçersiz")
    takas = str(data.get("takas", "")).strip().lower() in ("1", "true", "evet")
    garanti = _lower(data.get("garanti"))
    return {
        "Kilometre": _number(data, "km", "Kilometre"),
        "Motor Hacmi": _number(data, "motor_hacmi", "Motor hacmi"),
        "Motor Gücü": _number(data, "motor_gucu", "Motor gücü"),
        "Araç Yaşı": max(0.0, meta["referans_yili"] - year),
        "Marka": _brand(data.get("marka_name"), meta["kategoriler"]["Marka"]),
        "Garanti Durumu": "Garantisi Yok" if garanti in ("", "yok") else "Garantisi Var",
        "Takasa Uygun": "Takasa Uygun" if takas else "Takasa Uygun Değil",
        "Kimden": "Galeriden" if _lower(data.get("kimden")) == "galeriden" else "Sahibinden",
        # Eşleşmeyen değerler boş bırakılır; model en sık değeri kullanır.
        "Vites Tipi": VITES.get(_lower(data.get("vites"))),
        "Yakıt Tipi": YAKIT.get(_lower(data.get("yakit_tipi"))),
        "Kasa Tipi": KASA.get(_lower(data.get("kasa_tipi"))),
        "Çekiş": CEKIS.get(_lower(data.get("cekis"))),
    }


def estimate(data):
    import pandas as pd

    bundle = load_model()
    meta = bundle["meta"]
    row = to_features(data, meta)
    columns = meta["girdiler"]["sayisal"] + meta["girdiler"]["kategorik"]
    frame = pd.DataFrame([row], columns=columns)
    value = float(bundle["pipeline"].predict(frame)[0])
    band = meta["aralik_yuzde"] / 100

    result = {
        "tahmin": round(value, -3),
        "alt": round(value * (1 - band), -3),
        "ust": round(value * (1 + band), -3),
        "model": {
            "ad": meta["ad"],
            "kaynak": meta["kaynak"],
            "algoritma": meta["algoritma"],
            "ilan_sayisi": meta["ilan_sayisi"],
            "veri": meta["veri"],
            "r2": round(meta["test"]["R2"], 3),
            "ortanca_hata_yuzde": round(meta["test"]["ortanca_hata_yuzde"], 1),
            "aralik_yuzde": meta["aralik_yuzde"],
        },
        "girdi": row,
        # Eğitim verisinde fiyatlar bu değerde kırpıldı; üstündeki araçlar için
        # model bu değeri aşamaz.
        "ust_sinirda": value >= 0.95 * meta["fiyat_ust_siniri"],
    }
    price = data.get("fiyat")
    try:
        price = float(price)
    except (TypeError, ValueError):
        price = 0
    if price > 0:
        result["fark_yuzde"] = round((price - value) / value * 100, 1)
    return result
