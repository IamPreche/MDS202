# How long does a Seattle land use permit take?

**MDS202 Final Project · Fritzie T. Nuñez**

This project measures how long it takes for a Seattle land use permit to get issued, whether it differs by project type, and what changes when the permits still in review are also counted. It turns my Module 2–4 work into one pipeline that runs from start to finish with one command.

* **Decision-maker:** an SDCI (Seattle Department of Construction & Inspections) manager who plans the permit review work.
* **Decision:** where to focus staff or process changes to shorten waiting time, and what waiting time to tell applicants.
* **Main result:** see `reports/final_report.html` (or `.md`).

## Project structure

```
final_project/
├── README.md                 this file
├── requirements.txt          pinned package versions
├── run_pipeline.py           runs everything: data → cleaning → database → analysis → figures → report
├── src/permits/              the project code, one module per step
│   ├── config.py             paths and settings (all paths are relative to this folder)
│   ├── acquire.py            API download, retries, dated snapshots
│   ├── clean.py              cleaning rules and validation
│   ├── database.py           SQLite schema, loading, SQL queries
│   ├── analysis.py           summaries, drill-down, survival analysis (extension)
│   ├── figures.py            the 5 final figures
│   └── report.py             writes the final report from the results
├── tests/                    automatic tests (pytest)
├── scripts/benchmark.py      performance check on 10× data
├── notebooks/final_project.ipynb   runs the project in Google Colab and shows the results
├── data/raw/                 dated raw snapshots from the API (never changed)
├── data/interim/             parsed table
├── data/processed/           clean tables
├── db/permits.db             SQLite database (made by the pipeline)
├── reports/                  final report, figures, figure log, tables
└── docs/                     data dictionary, AI-use note, reflection, defense notes, peer audit response
```

## How to run it (fresh-run test)

You need Python 3.10–3.13. No API token is needed, because the dated raw snapshots are included in `data/raw/`.

```bash
# 1. go to the project folder
cd final_project

# 2. (recommended) make a clean environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. install the pinned packages
pip install -r requirements.txt

# 4. run the whole pipeline (about 10 seconds)
python run_pipeline.py

# 5. run the tests
python -m pytest -q

# 6. (optional) performance check on 10× data (about 30 seconds)
python scripts/benchmark.py
```

**In Google Colab:** upload the `final_project` folder to your Google Drive, open `notebooks/final_project.ipynb` in Colab, and choose Runtime → Run all. The notebook installs the packages, runs the pipeline and the tests, and shows the report.

### Expected results

After step 4 you should have `reports/final_report.html`, five figures in `reports/figures/`, and `db/permits.db`. The last line printed shows the median processing time, and it must match the numbers in the report. Running the pipeline again gives exactly the same results, because it uses the same dated snapshot and a fixed random seed (2026).

### Downloading new data (optional)

`python run_pipeline.py --refresh` downloads new snapshots from the API. This needs a free app token from data.seattle.gov (Profile → Developer Settings → Create New App Token), set as an environment variable:

```bash
export SEATTLE_APP_TOKEN=your-token      # Windows PowerShell: $env:SEATTLE_APP_TOKEN="your-token"
```

In Colab, add it in Secrets (key icon) as `SEATTLE_APP_TOKEN`. **The token is never written in the code, a notebook or this repository.** New data will change the numbers in the report.

## Data

| Dataset | Source | Snapshot | Licence |
|---|---|---|---|
| Land Use Permits (`ht3q-kdvx`) | City of Seattle Open Data, SDCI, API v3 | `data/raw/land_use_permits_<date>.json` | Public Domain |
| Building Permits (`76t5-zqzr`), only rows with a RelatedMup | City of Seattle Open Data, SDCI, API v3 | `data/raw/building_permits_relatedmup_<date>.json` | Public Domain |

The two datasets are linked by `building_permit.related_mup` → `land_use_permit.permit_num`. Column meanings are in `docs/data_dictionary.md`.

## What the pipeline does

1. **Acquire:** reuses the dated snapshot, or downloads all pages (retries on throttling, stops on errors, stops on the last page). Stops if a required field is missing.
2. **Clean:** fixes types, removes duplicates and placeholder values (1900-01-01 dates, $0/$1 costs, impossible costs), computes processing days, and validates the result. The counts are saved in `reports/cleaning_log.csv`.
3. **Database:** builds `db/permits.db` with primary and foreign keys, and checks that the loaded rows match the source (`reports/database_reconciliation.csv`).
4. **Analyse:** summaries by project type, yearly trends, a drill-down by period, a sampling simulation, and the extension. It also checks that SQL and pandas give the same averages.
5. **Figures and report:** five figures with titles written from the numbers, and the final report.

**Extension: survival analysis (Kaplan–Meier).** Permits still in review have no processing time, so looking only at issued permits makes the wait look shorter (survivorship bias). The Kaplan–Meier method also counts the waiting permits for as long as they have waited so far. Code: `analysis.survival_data()` and `analysis.kaplan_meier()`. Tests: `tests/test_database_and_analysis.py`.

## Tests

`python -m pytest -q` runs 27 tests on small hand-made data where the right answer is known:

* **Cleaning:** duplicates, placeholders, commas in numbers, wrong date order, labels, validation, and that the optimized and original code give identical results.
* **Acquisition:** paging, throttling back-off, error codes, a missing token, a missing field, and reusing the snapshot.
* **Database and analysis:** all rows loaded, the foreign key is enforced, one-to-many join counts, SQL equals pandas, the Kaplan–Meier textbook example, and the survival data rules.

## Responsible practice

* **Licence:** Public Domain. The City of Seattle is cited as the source.
* **Privacy:** the data has addresses and exact locations, and many permits are for single family homes, so a record can point to a real person even without a name. The report only shows summaries by group, never individual permits or addresses.
* **Secrets:** the token is read from an environment variable only (`acquire.get_token()`).
* **AI use:** see `docs/ai_use.md`.
* **Limits:** see the "Limits" section of the report.
