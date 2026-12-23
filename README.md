# OtoBul

A listings site where people can post, search and save car and real estate listings. The front end is Flutter (web), the back end is Flask and the database is MySQL. For cars, a machine learning model we trained in a separate project, [AracTahmin](https://github.com/RdvnUmt/AracTahmin), estimates the market value.

Built by a team of three for the BİL 372 Database Systems course (2025). The price estimate was added later.

![Home page with listings](docs/ana-sayfa.jpg)

| Listing details | Filtering (transmission: automatic, fuel: diesel) |
|---|---|
| ![Listing details](docs/ilan-detay.jpg) | ![Filtered results](docs/filtre.jpg) |

The site itself is in Turkish. The listings in the screenshots are sample data, and the photos are stock images chosen by category.

## Features

- **Account:** Sign up, log in, update profile details, delete the account. Passwords are stored with bcrypt.
- **Posting listings:** There are eight listing types, each with its own fields:
  - Vehicles: car, motorcycle, caravan, truck
  - Real estate: home, land, tourist facility, timeshare
- **Search:** Filter by category and by type-specific fields (transmission, fuel, number of rooms, zoning status and so on), sort by price or date, and page through results.
- **Favorites and my listings:** Save listings to favorites. List, edit and delete your own.
- **AI price estimate:** A car listing shows the estimated market value and how far the asking price is above or below it. When posting a listing, you can also get a price suggestion from the details in the form.

<details>
<summary>Listing form</summary>

![Listing form](docs/ilan-ver.jpg)

</details>

## AI price estimate

![Price estimate on a listing page](docs/tahmin-ilan.jpg)

The model was trained in the [AracTahmin](https://github.com/RdvnUmt/AracTahmin) project, where we collected over 44,000 used car listings from 21 brands on arabam.com and compared four models. For OtoBul we retrained the same Gradient Boosting model using only the fields in OtoBul's listing form:

| Input | OtoBul field |
|---|---|
| Brand | `marka_name` |
| Car age | `model_yili` |
| Mileage, engine power, engine size | `km`, `motor_gucu`, `motor_hacmi` |
| Transmission, fuel, body type, drivetrain | `vites`, `yakit_tipi`, `kasa_tipi`, `cekis` |
| Warranty, trade-in, seller type | `garanti`, `takas`, `kimden` |

With these limited inputs, R² on the test set is 0.956 (0.964 for the model that uses every feature). For half of the cars, the estimate is within 7.8% of the asking price. The price range on the page is ±17%: the actual price of 80% of the cars in the test set falls within it.

**How it is connected:**

- [`otobul_model.py`](https://github.com/RdvnUmt/AracTahmin/blob/main/otobul_model.py) in AracTahmin trains the model and saves it as `otobul_fiyat.joblib`. In this repo the file is in [`backend/app/ml/`](backend/app/ml/).
- The [`tahmin`](backend/app/blueprints/tahmin/) blueprint in the back end loads the model on the first request. It maps OtoBul's options to the values the model knows (for example "LPG" → "LPG & Benzin", "Arkadan Çekiş" → "Arkadan İtiş") and returns the estimate from `POST /tahmin/otomobil`.
- In the front end, the listing page shows the estimate automatically. The listing form has a "Piyasa değerini tahmin et" (estimate market value) button, and "Bu fiyatı kullan" (use this price) copies the estimate into the price field.

<details>
<summary>Price suggestion while posting a listing</summary>

![Price estimate in the listing form](docs/tahmin-form.jpg)

</details>

**Limitations:** Estimates work only for cars from the 21 brands in the data. Prices are mostly from November 2025 listings. Prices in the training data were capped at 2.45 million TL, so the model cannot tell cars above that apart. The page shows a warning in that case.

## Architecture

```mermaid
flowchart LR
    A["Flutter web front end"] -- "JSON / HTTP" --> B["Flask REST API<br/>routes → controller → service"]
    B -- "SQLAlchemy + PyMySQL" --> C[("MySQL")]
    B -- "joblib" --> D["Price model<br/>(AracTahmin, scikit-learn)"]
```

In the back end, each listing type is a separate Flask blueprint with three layers: `routes.py` receives the request, `controller.py` prepares the SQL, and `service.py` runs the query and turns errors into responses. The queries are handwritten SQL rather than an ORM, and values are always passed as parameters.

### Database

The schema uses a supertype/subtype structure. Fields shared by all listings (title, price, address, owner) are in the `Ilan` table, and type-specific fields are in subtables:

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

There are also `Kullanici` (user), `Adres` (address), `Kategori` (category) and `Favori` (favorite) tables, plus `Marka → Seri → Model` (brand, series, model) for vehicles, for a total of 19 tables. When a listing is deleted, `ON DELETE CASCADE` removes its rows in the subtables. The full schema is in [`database/setup_all.sql`](database/setup_all.sql).

### API

| Endpoint | What it does |
|---|---|
| `POST /signup`, `POST /login`, `GET /logout`, `GET /user` | Sign up, log in, log out, current user |
| `/user/get`, `/user/update`, `/user/delete` | User details |
| `/<type>/add`, `/<type>/get`, `/<type>/update`, `/<type>/delete` | Listing operations. `<type>`: `otomobil` (car), `motosiklet` (motorcycle), `karavan` (caravan), `tir` (truck), `konut` (home), `arsa` (land), `turistik` (tourist facility), `devre` (timeshare) |
| `/favori/add`, `/favori/get`, `/favori/delete` | Favorites |
| `/adres/add`, `/adres/get`, `/adres/update`, `/adres/delete` | Addresses |
| `POST /tahmin/otomobil` | Estimated market value for a car (AracTahmin model) |

`/<type>/get` accepts filters and sorting:

```json
{"where": {"sehir": "Ankara", "vites": "Otomatik"}, "orderby": {"fiyat": "ASC"}, "limit": 20}
```

Examples of every request are in the Postman collection in [`postman/`](postman/).

## Running it

You need Python 3.12, MySQL 8 and Flutter 3.38 or later.

**1. Database**

To run MySQL with Docker:

```bash
docker run -d --name otobul-db -e MYSQL_ROOT_PASSWORD=sifre -p 3306:3306 mysql:8.4 --lower-case-table-names=1
docker exec -i otobul-db mysql -uroot -psifre < database/setup_all.sql
```

The code writes table names in lowercase. MySQL is case-sensitive on Linux, so the `--lower-case-table-names=1` setting is needed there. On Windows it is the default.

**2. Back end**

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
set DATABASE_URL=mysql://root:sifre@localhost:3306/bil372proje    # macOS / Linux: export ...
python run.py
```

The server starts at `http://127.0.0.1:8080`. Settings are read from environment variables:

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `mysql://root:123456@localhost:3306/bil372proje` | Database connection |
| `SECRET_KEY` | random on each run | Key that signs session cookies |
| `FLASK_DEBUG` | off | `1` turns on debug mode |

**3. Front end**

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

The front end looks for the back end at the address in `frontend/lib/core/config/api_config.dart`. If the back end is not running, the home page shows sample listings.

## Folders

```
backend/
  run.py                  starts the server
  app/app.py              application, login and sign-up
  app/blueprints/<type>/  routes / controller / service files for each listing type
  app/blueprints/tahmin/  price estimate endpoint
  app/ml/                 model file trained in AracTahmin
  app/policies/           listing owner check
  app/utils/              database connection, query helpers
frontend/lib/
  features/               screens: home, listing details, posting, account, login
  core/services/          API requests
database/
  setup_all.sql           schema and sample data
  migrations/             CRUD queries for each table
postman/                  API examples
```

## Team

- Rıdvan Umut Ünal ([@RdvnUmt](https://github.com/RdvnUmt))
- Yusuf Mirza Çoban ([@MalumMRZ](https://github.com/MalumMRZ))
- Taha Denizbek Tavlan ([@TahaTvln01](https://github.com/TahaTvln01))

## License

[MIT](LICENSE)
