"""Step 2: clean the data (Module 2 Activity 5 rules, Module 3 analysis-ready data,
with the faster versions from Module 4 Activity 2).

fast=True uses the optimized code; fast=False is my original code. Both give identical
results (checked in tests/test_clean.py and scripts/benchmark.py).
"""
import numpy as np
import pandas as pd

# raw API field -> column name used in the project
RENAME = {"permitnum": "PermitNum", "permitclass": "PermitClass",
          "permitclassmapped": "PermitClassMapped", "permittypemapped": "PermitTypeMapped",
          "permittypedesc": "PermitTypeDesc", "statuscurrent": "StatusCurrent",
          "applieddate": "AppliedDate", "issueddate": "IssuedDate",
          "estprojectcost": "EstProjectCost", "housingunitsadded": "HousingUnitsAdded"}

STATUS_GROUPS = {"Completed": "Finished", "Closed": "Finished", "Issued": "Issued",
                 "Canceled": "Stopped", "Withdrawn": "Stopped", "Expired": "Stopped"}

MAX_COST = 5_000_000_000          # above this, a cost is treated as an entry error


def _labels_by_row(s):
    return s.str.strip().replace("N/A", "Unknown").fillna("Unknown")


def _labels_once(s):
    # only a few different labels: clean each one once and map it back
    mapping = {u: ("Unknown" if u.strip() == "N/A" else u.strip()) for u in s.dropna().unique()}
    return s.map(mapping).fillna("Unknown")


def clean_land_use(df_raw, access_date, fast=True):
    """Return one row per land use permit with correct types, placeholders removed,
    and ProcessingDays (issued - applied)."""
    keep = [c for c in RENAME if c in df_raw.columns]
    df = df_raw[keep].rename(columns=RENAME)
    if "PermitTypeDesc" not in df.columns:
        df["PermitTypeDesc"] = np.nan

    # numbers and dates (stored as text by the API)
    for col in ["EstProjectCost", "HousingUnitsAdded"]:
        s = df[col]
        if not fast:
            s = s.astype(str)
        if s.dtype == object and (not fast or s.str.contains(",", regex=False).any()):
            s = s.str.replace(",", "", regex=False)
        df[col] = pd.to_numeric(s, errors="coerce")
    for col in ["AppliedDate", "IssuedDate"]:
        df[col] = pd.to_datetime(df[col], format="ISO8601" if fast else None, errors="coerce")

    # IDs and duplicates
    df["PermitNum"] = df["PermitNum"].str.strip().str.upper()
    if not fast:
        df = df.drop_duplicates()
    df = df.drop_duplicates(subset="PermitNum", keep="first")

    # categories
    clean_labels = _labels_once if fast else _labels_by_row
    for col in ["PermitClass", "PermitClassMapped"]:
        df[col] = clean_labels(df[col])
    df["StatusGroup"] = df["StatusCurrent"].map(STATUS_GROUPS).fillna("In Review")

    # placeholders and impossible values become missing (the row is kept)
    df.loc[df["EstProjectCost"] <= 1, "EstProjectCost"] = np.nan
    df.loc[df["EstProjectCost"] > MAX_COST, "EstProjectCost"] = np.nan
    df.loc[df["HousingUnitsAdded"] < 0, "HousingUnitsAdded"] = np.nan

    access = pd.Timestamp(access_date)
    for col in ["AppliedDate", "IssuedDate"]:
        bad = (df[col].dt.year == 1900) | (df[col] > access)
        df.loc[bad, col] = pd.NaT

    # derived columns
    df["ProcessingDays"] = (df["IssuedDate"] - df["AppliedDate"]).dt.days
    df["DateIssue"] = df["ProcessingDays"] < 0
    df.loc[df["DateIssue"], "ProcessingDays"] = np.nan
    df["AppliedYear"] = df["AppliedDate"].dt.year
    return df.reset_index(drop=True)


def cleaning_log(df_raw, clean):
    """Counts for the documentation: what each cleaning rule changed."""
    raw = df_raw.rename(columns=RENAME)
    cost = pd.to_numeric(raw["EstProjectCost"].astype(str).str.replace(",", "", regex=False), errors="coerce")
    applied = pd.to_datetime(raw["AppliedDate"], errors="coerce")
    issued = pd.to_datetime(raw["IssuedDate"], errors="coerce")
    return pd.DataFrame([
        ("Raw rows", len(raw)),
        ("Duplicate PermitNum removed", len(raw) - len(clean)),
        ("PermitClass 'N/A' -> 'Unknown'", int((raw["PermitClass"] == "N/A").sum())),
        ("Cost 0 or 1 -> missing", int((cost <= 1).sum())),
        (f"Cost above {MAX_COST:,} -> missing", int((cost > MAX_COST).sum())),
        ("Dates 1900-01-01 -> missing", int(((applied.dt.year == 1900) | (issued.dt.year == 1900)).sum())),
        ("Issued before applied -> ProcessingDays missing", int(clean["DateIssue"].sum())),
        ("Clean rows", len(clean)),
        ("Permits with a valid ProcessingDays", int(clean["ProcessingDays"].notna().sum())),
    ], columns=["Step", "Rows"])


def clean_building(bp_raw, land_use_ids):
    """One row per (building permit, related land use permit). Cells with several MUP numbers
    are split so each cell holds one value. Matched = the land use permit exists."""
    bp = bp_raw.rename(columns={"permitnum": "BPPermitNum", "relatedmup": "RelatedMup",
                                "permitclass": "BPClass", "statuscurrent": "BPStatus",
                                "issueddate": "BPIssuedDate", "estprojectcost": "BPEstCost"})
    for col in ["BPClass", "BPStatus", "BPIssuedDate", "BPEstCost"]:
        if col not in bp.columns:
            bp[col] = np.nan
    bp["BPPermitNum"] = bp["BPPermitNum"].str.strip().str.upper()
    bp["RelatedMup"] = bp["RelatedMup"].astype(str).str.upper().str.replace(" ", "", regex=False)
    bp["RelatedMup"] = bp["RelatedMup"].str.split(r"[,;]")
    bp = bp.explode("RelatedMup")
    bp = bp[bp["RelatedMup"] != ""]
    bp["BPEstCost"] = pd.to_numeric(bp["BPEstCost"], errors="coerce")
    bp["BPIssuedDate"] = pd.to_datetime(bp["BPIssuedDate"], format="ISO8601", errors="coerce")
    bp = bp.drop_duplicates(subset=["BPPermitNum", "RelatedMup"])
    bp["Matched"] = bp["RelatedMup"].isin(set(land_use_ids))
    return bp.reset_index(drop=True)


def validate_clean(df):
    """Checks that must always hold after cleaning. Raises AssertionError if not."""
    assert df["PermitNum"].is_unique, "duplicate permit numbers"
    assert pd.api.types.is_datetime64_any_dtype(df["AppliedDate"]), "AppliedDate is not a date"
    assert pd.api.types.is_numeric_dtype(df["EstProjectCost"]), "EstProjectCost is not numeric"
    assert not (df["PermitClass"] == "N/A").any(), "'N/A' left in PermitClass"
    assert (df["EstProjectCost"].dropna() > 1).all(), "placeholder costs left"
    assert (df["ProcessingDays"].dropna() >= 0).all(), "negative processing days"
    assert not (df["AppliedDate"].dt.year == 1900).any(), "1900 placeholder dates left"
    return True
