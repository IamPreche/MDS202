"""Project settings and folder paths. Every path is relative to the project folder,
so the project runs on any computer (or in Colab) without editing paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
DB_DIR = ROOT / "db"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

# City of Seattle Open Data (Socrata API v3)
API_BASE = "https://data.seattle.gov/api/v3/views/{dataset_id}/query.json"
LAND_USE_ID = "ht3q-kdvx"
BUILDING_ID = "76t5-zqzr"
TOKEN_ENV = "SEATTLE_APP_TOKEN"          # the token is read from this environment variable only
PAGE_SIZE = 1000

LAND_USE_QUERY = "SELECT *"
BUILDING_QUERY = ("SELECT permitnum, relatedmup, permitclass, statuscurrent, issueddate, estprojectcost "
                  "WHERE relatedmup IS NOT NULL ORDER BY permitnum")

LAND_USE_PREFIX = "land_use_permits_"
BUILDING_PREFIX = "building_permits_relatedmup_"

# fields the analysis needs; the pipeline stops if the API stops sending them
REQUIRED_LAND_USE_FIELDS = {"permitnum", "permitclass", "permitclassmapped", "permittypemapped",
                            "statuscurrent", "applieddate", "issueddate", "estprojectcost",
                            "housingunitsadded"}
REQUIRED_BUILDING_FIELDS = {"permitnum", "relatedmup"}

SEED = 2026
SMALL_GROUP = 100        # groups with fewer permits are marked as too small to compare strongly
