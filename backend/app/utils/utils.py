import os
import re

import sqlalchemy

# Bağlantı adresi ortam değişkeninden okunur; yoksa yerel geliştirme veritabanı kullanılır.
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "mysql://root:123456@localhost:3306/bil372proje")
engine = sqlalchemy.create_engine(
    DATABASE_URL,
)

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def column(name):
    """Sütun adını SQL'e koymadan önce doğrular.

    Değerler parametre olarak gönderiliyor, ama sütun adları sorgu metnine
    yazılıyor. Bu yüzden yalnızca harf, rakam ve alt çizgiye izin veriyoruz.
    """
    if not isinstance(name, str) or not _IDENTIFIER.match(name):
        raise ValueError(f"Geçersiz alan adı: {name!r}")
    return name


def set_clause(data):
    """UPDATE için "a = :a, b = :b" metnini oluşturur."""
    return ", ".join(f"{column(item)} = :{item}" for item in data.keys())


def dynamic_insert_parser(data):
    columns = [column(item) for item in data.keys()]
    resultstr = "(" + ", ".join(columns) + ") VALUES (" + \
        ", ".join(f":{item}" for item in columns) + ");"
    return resultstr, data


def get_method_parser(data):
    filter_str = ""

    if data.get('where'):
        conditions = []
        for item in data["where"].keys():
            data[item] = data['where'][item]
            conditions.append(f"{column(item)} = :{item}")
        filter_str = "WHERE " + " AND ".join(conditions)

    if data.get('orderby'):
        # {"fiyat": "DESC"} biçiminde: sütun ve yön
        orders = []
        for item, direction in data["orderby"].items():
            direction = str(direction).upper()
            if direction not in ("ASC", "DESC"):
                direction = "ASC"
            orders.append(f"{column(item)} {direction}")
        filter_str = filter_str + " ORDER BY " + ", ".join(orders)

    try:
        limit = int(data.get('limit') or 25)
    except (TypeError, ValueError):
        limit = 25
    filter_str = filter_str + f" LIMIT {max(1, min(limit, 500))};"

    return filter_str, data
