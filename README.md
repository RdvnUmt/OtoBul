# OtoBul

Araç ve emlak ilanlarının verildiği, arandığı ve favorilere eklendiği bir ilan sitesi. Arayüz Flutter (web), arka uç Flask, veritabanı MySQL.

BİL 372 Veritabanı Sistemleri dersi için üç kişilik bir ekiple geliştirildi (2025).

![Ana sayfa: ilan listesi](docs/ana-sayfa.jpg)

| İlan detayı | Filtreleme (vites: otomatik, yakıt: dizel) |
|---|---|
| ![İlan detayı](docs/ilan-detay.jpg) | ![Filtre sonucu](docs/filtre.jpg) |

Ekran görüntülerindeki ilanlar örnek veridir. İlan fotoğrafları kategoriye göre seçilen hazır görsellerdir.

## Neler yapılabiliyor

- **Hesap:** Kayıt olma, giriş, profil bilgilerini güncelleme, hesabı silme. Şifreler bcrypt ile saklanıyor.
- **İlan verme:** Sekiz ilan türü var. Her türün kendine özgü alanları bulunuyor:
  - Vasıta: otomobil, motosiklet, karavan, tır
  - Emlak: konut, arsa, turistik tesis, devre mülk
- **Arama:** Kategoriye ve türe özgü alanlara göre filtreleme (vites, yakıt, oda sayısı, imar durumu...), fiyata ve tarihe göre sıralama, sayfalama.
- **Favoriler ve ilanlarım:** İlanları favorilere ekleme, kendi ilanlarını listeleme, düzenleme ve silme.

<details>
<summary>İlan verme formu</summary>

![İlan verme formu](docs/ilan-ver.jpg)

</details>

## Mimari

```mermaid
flowchart LR
    A["Flutter web arayüzü"] -- "JSON / HTTP" --> B["Flask REST API<br/>routes → controller → service"]
    B -- "SQLAlchemy + PyMySQL" --> C[("MySQL")]
```

Arka uçta her ilan türü ayrı bir Flask blueprint'i. Her blueprint üç katmandan oluşuyor: `routes.py` isteği alıyor, `controller.py` SQL'i hazırlıyor, `service.py` sorguyu çalıştırıp hataları yanıta çeviriyor. Sorgular ORM yerine elle yazılmış SQL; değerler her zaman parametre olarak gönderiliyor.

### Veritabanı

Şema genelleme/özelleştirme (supertype/subtype) yapısında. Bütün ilanların ortak alanları (başlık, fiyat, adres, sahibi) `Ilan` tablosunda; türe özgü alanlar alt tablolarda:

```mermaid
flowchart TD
    Ilan --> Vasita_Ilan
    Ilan --> Emlak_Ilan
    Vasita_Ilan --> Otomobil
    Vasita_Ilan --> Motosiklet
    Vasita_Ilan --> Karavan
    Vasita_Ilan --> Tir
    Emlak_Ilan --> Arsa
    Emlak_Ilan --> Yerleske_Ilan
    Yerleske_Ilan --> Konut_Ilan
    Yerleske_Ilan --> Turistik_Tesis
    Yerleske_Ilan --> Devre_Mulk
```

Bunlara ek olarak `Kullanici`, `Adres`, `Kategori`, `Favori` ve araçlar için `Marka → Seri → Model` tabloları var; toplam 19 tablo. Bir ilan silindiğinde alt tablolardaki kayıtları `ON DELETE CASCADE` ile siliniyor. Şemanın tamamı [`database/setup_all.sql`](database/setup_all.sql) dosyasında.

### API

| Uç nokta | Ne yapar |
|---|---|
| `POST /signup`, `POST /login`, `GET /logout`, `GET /user` | Kayıt, giriş, çıkış, oturumdaki kullanıcı |
| `/user/get`, `/user/update`, `/user/delete` | Kullanıcı bilgileri |
| `/<tür>/add`, `/<tür>/get`, `/<tür>/update`, `/<tür>/delete` | İlan işlemleri. `<tür>`: `otomobil`, `motosiklet`, `karavan`, `tir`, `konut`, `arsa`, `turistik`, `devre` |
| `/favori/add`, `/favori/get`, `/favori/delete` | Favoriler |
| `/adres/add`, `/adres/get`, `/adres/update`, `/adres/delete` | Adresler |

`/<tür>/get` isteğine filtre ve sıralama gönderilebilir:

```json
{"where": {"sehir": "Ankara", "vites": "Otomatik"}, "orderby": {"fiyat": "ASC"}, "limit": 20}
```

Bütün istekler için örnekler [`postman/`](postman/) klasöründeki Postman koleksiyonunda.

## Çalıştırma

Gerekenler: Python 3.12, MySQL 8, Flutter 3.38 veya üstü.

**1. Veritabanı**

MySQL'i Docker ile çalıştırmak için:

```bash
docker run -d --name otobul-db -e MYSQL_ROOT_PASSWORD=sifre -p 3306:3306 mysql:8.4 --lower-case-table-names=1
docker exec -i otobul-db mysql -uroot -psifre < database/setup_all.sql
```

Kod tablo adlarını küçük harfle yazıyor. Linux'ta MySQL büyük-küçük harf ayırdığı için `--lower-case-table-names=1` ayarı gerekli; Windows'ta varsayılan olarak böyle.

**2. Arka uç**

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
set DATABASE_URL=mysql://root:sifre@localhost:3306/bil372proje    # macOS / Linux: export ...
python run.py
```

Sunucu `http://127.0.0.1:8080` adresinde açılır. Ayarlar ortam değişkenleriyle verilir:

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `DATABASE_URL` | `mysql://root:123456@localhost:3306/bil372proje` | Veritabanı bağlantısı |
| `SECRET_KEY` | her çalıştırmada rastgele | Oturum çerezlerini imzalayan anahtar |
| `FLASK_DEBUG` | kapalı | `1` olursa hata ayıklama modu açılır |

**3. Arayüz**

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

Arayüz arka ucu `frontend/lib/core/config/api_config.dart` dosyasındaki adreste arar. Arka uç çalışmıyorsa ana sayfa örnek ilanları gösterir.

## Klasörler

```
backend/
  run.py                  sunucuyu başlatır
  app/app.py              uygulama, giriş ve kayıt
  app/blueprints/<tür>/   her ilan türünün routes / controller / service dosyaları
  app/policies/           ilan sahibi kontrolü
  app/utils/              veritabanı bağlantısı, sorgu yardımcıları
frontend/lib/
  features/               ekranlar: ana sayfa, ilan detay, ilan verme, hesap, giriş
  core/services/          API istekleri
database/
  setup_all.sql           şema ve örnek veriler
  migrations/             tablo tablo CRUD sorguları
postman/                  API örnekleri
```

## Ekip

- Rıdvan Umut Ünal ([@RdvnUmt](https://github.com/RdvnUmt))
- Yusuf Mirza Çoban ([@MalumMRZ](https://github.com/MalumMRZ))
- Taha Denizbek Tavlan ([@TahaTvln01](https://github.com/TahaTvln01))

## Lisans

[MIT](LICENSE)
