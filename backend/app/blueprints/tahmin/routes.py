from flask import Blueprint, request

from app.blueprints.tahmin.service import TahminHatasi, estimate

tahmin_route = Blueprint("tahmin_route", __name__)


@tahmin_route.route("/otomobil", methods=["POST"])
def tahmin_otomobil():
    """Otomobil ilanı için piyasa değeri tahmini (AracTahmin modeli)."""
    data = request.get_json(silent=True) or {}
    try:
        return estimate(data), 200
    except TahminHatasi as e:
        return {"hata": str(e)}, 422
    except (FileNotFoundError, ImportError):
        return {"hata": "Fiyat modeli yüklenemedi"}, 503
