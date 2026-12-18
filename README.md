# 🚦 Road Safety Insights

A Streamlit web app for exploring and managing UK road collision data. Registered users log in
(passwords hashed with bcrypt), see a dashboard of how speed limit, lighting and time of day relate
to the severity of collisions, and can add, edit and delete collision records stored in SQLite.

Built for **CST1510 Programming for Data Communication and Networks, Coursework 2** (Middlesex University).

## Data

- **Source:** Department for Transport, *Road Safety Data: collisions 2025*
  (police-reported personal-injury road collisions in Great Britain), published as open data under the
  Open Government Licence v3.0.
- **In this repo:** `data/dft_collisions_2025_sample.csv`, a random sample of 8,000 of the 101,525
  collisions (all 44 original columns, seed 1510). Rebuild it from the full file with
  `python scripts/make_sample.py <full-file.csv>`.
- Variables are numeric codes (for example `weather_conditions = 2` means *Raining, no high winds*);
  `src/codes.py` translates them using the DfT data guide.

## Features

| Area | What it does |
|---|---|
| Data | pandas loads the CSV, checks the columns, converts types, drops bad rows (bad date, unknown severity, invalid speed limit, duplicates) and reports what it dropped |
| Classes | `Collision`, `User`, `CollisionDataLoader`, `DatabaseManager`, `UserRepository`, `CollisionRepository`, `AuthService`, `CollisionAnalytics` |
| Auth | Register and log in; bcrypt with a per-password salt; password rules; same error for unknown user and wrong password; change password |
| Database | SQLite tables `users` and `collisions`; full CRUD with `?` placeholders only |
| Dashboard | Protected pages; metrics (collisions, casualties, fatal rate); charts of fatal rate by speed limit and by light conditions, severity counts, collisions by hour; map; filters |
| Roles | The first account is `admin`. Analysts can delete only the records they added; admins can delete any |

## Install

Requires Python 3.10 or newer.

```bash
git clone https://github.com/parsa120116/cst1510-road-safety-insights.git
cd cst1510-road-safety-insights
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
```

Optional: copy `.env.example` to `.env` to change the database path, the data file or the bcrypt cost.
The app runs with sensible defaults without a `.env`.

## Run

```bash
streamlit run Home.py
```

Open http://localhost:8501, choose **Register**, create an account, then log in.
On first start the app creates `data/road_safety.db` and loads the 8,000 collisions into it (a few
seconds). The first account you register becomes the admin.

## Tests

```bash
python -m pytest -v
```

30 tests in `tests/` cover data cleaning, bcrypt hashing and login (including a mocked `checkpw`),
CRUD, SQL-injection attempts, analytics and first-run seeding. Every test uses a fresh in-memory or
temporary database, so the real database is never touched.

## Project structure

```
cst1510-road-safety-insights/
├── Home.py                     # entry page: login and registration
├── pages/
│   ├── 1_Dashboard.py          # protected: metrics and charts
│   ├── 2_Manage_Collisions.py  # protected: search, add, edit, delete
│   └── 3_Account.py            # protected: change password
├── src/
│   ├── config.py               # settings from environment / .env
│   ├── codes.py                # DfT code -> label lookups
│   ├── models.py               # Collision and User classes
│   ├── data_loader.py          # CSV -> cleaned DataFrame -> Collision objects
│   ├── database.py             # SQLite connection and schema
│   ├── repositories.py         # CRUD for users and collisions
│   ├── auth.py                 # bcrypt registration and login
│   ├── analytics.py            # dashboard numbers
│   ├── services.py             # wires everything together, seeds the DB once
│   └── ui.py                   # Streamlit helpers: cache, login guard, sidebar
├── tests/                      # pytest suite (30 tests)
├── data/dft_collisions_2025_sample.csv
├── scripts/make_sample.py
├── docs/                       # screenshots and saved test results
├── requirements.txt
├── .env.example
└── .gitignore                  # keeps .env, secrets.toml and *.db out of git
```

## Security notes

- Passwords are never stored: only bcrypt hashes (cost 12, random salt per password).
- All SQL uses `?` placeholders. Column names used for sorting are checked against an allow-list.
- `.env`, `.streamlit/secrets.toml` and the database file are in `.gitignore`.
- The session stores only the user's id, name and role, never the password or hash.

## Deploying to Streamlit Community Cloud (optional)

1. Push this repository to GitHub.
2. On share.streamlit.io choose **New app**, pick the repo, branch `main` and main file `Home.py`.
3. No secrets are required. To change settings, add them under **Settings → Secrets** in TOML form
   (for example `BCRYPT_ROUNDS = "12"`); Streamlit exposes them as environment variables.
4. The Cloud file system is temporary: the SQLite database is rebuilt from the CSV when the app restarts,
   so accounts and edits made online are not permanent.

## Licence and credits

Data: © Crown copyright, Department for Transport, Open Government Licence v3.0. Code written for
university coursework.
