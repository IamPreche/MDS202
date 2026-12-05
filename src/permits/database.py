"""Step 3: build the SQLite database (Module 3 Activity 2).

permit_class 1 ─< M land_use_permit 1 ─< M building_permit
"""
import sqlite3

import pandas as pd

SCHEMA = """
CREATE TABLE permit_class (
    class_id      INTEGER PRIMARY KEY,
    class_name    TEXT NOT NULL UNIQUE,
    class_mapped  TEXT NOT NULL
);
CREATE TABLE land_use_permit (
    permit_num          TEXT PRIMARY KEY,
    class_id            INTEGER NOT NULL REFERENCES permit_class(class_id),
    permit_type         TEXT,
    status_current      TEXT,
    status_group        TEXT,
    applied_date        TEXT,      -- ISO date YYYY-MM-DD
    issued_date         TEXT,
    est_project_cost    REAL,
    housing_units_added INTEGER
);
CREATE TABLE building_permit (
    bp_permit_num   TEXT NOT NULL,
    related_mup     TEXT NOT NULL REFERENCES land_use_permit(permit_num),
    bp_class        TEXT,
    bp_status       TEXT,
    bp_issued_date  TEXT,
    bp_est_cost     REAL,
    PRIMARY KEY (bp_permit_num, related_mup)
);
"""


def _iso(s):
    return s.dt.strftime("%Y-%m-%d").where(s.notna(), None)


def build_database(clean, bp, db_path):
    """Create the database from scratch and load it. Returns the reconciliation table.
    Only building permits that match a land use permit are loaded (foreign key)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)

    classes = (clean[["PermitClass", "PermitClassMapped"]].drop_duplicates()
               .sort_values("PermitClass").reset_index(drop=True))
    if classes["PermitClass"].duplicated().any():
        raise ValueError("PermitClass does not determine PermitClassMapped (functional dependency broken)")
    classes.insert(0, "class_id", range(1, len(classes) + 1))
    classes.columns = ["class_id", "class_name", "class_mapped"]

    lu = clean.merge(classes, left_on="PermitClass", right_on="class_name", how="left")
    lu_db = pd.DataFrame({
        "permit_num": lu["PermitNum"], "class_id": lu["class_id"],
        "permit_type": lu["PermitTypeMapped"], "status_current": lu["StatusCurrent"],
        "status_group": lu["StatusGroup"], "applied_date": _iso(lu["AppliedDate"]),
        "issued_date": _iso(lu["IssuedDate"]), "est_project_cost": lu["EstProjectCost"],
        "housing_units_added": lu["HousingUnitsAdded"].astype("Int64")})

    matched = bp[bp["Matched"]]
    bp_db = pd.DataFrame({
        "bp_permit_num": matched["BPPermitNum"], "related_mup": matched["RelatedMup"],
        "bp_class": matched["BPClass"], "bp_status": matched["BPStatus"],
        "bp_issued_date": _iso(matched["BPIssuedDate"]), "bp_est_cost": matched["BPEstCost"]})

    classes.to_sql("permit_class", con, if_exists="append", index=False)
    lu_db.to_sql("land_use_permit", con, if_exists="append", index=False)
    bp_db.to_sql("building_permit", con, if_exists="append", index=False)
    con.commit()

    problems = con.execute("PRAGMA foreign_key_check").fetchall()
    if problems:
        raise ValueError(f"Foreign key problems: {problems[:5]}")

    count = lambda t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    reconcile = pd.DataFrame({
        "Table": ["permit_class", "land_use_permit", "building_permit"],
        "Source rows": [len(classes), len(clean), len(bp)],
        "Loaded rows": [count("permit_class"), count("land_use_permit"), count("building_permit")],
        "Note": ["One row per project type", "Should equal source rows",
                 f"{(~bp['Matched']).sum()} building permits had no matching land use permit and were not loaded"]})
    con.close()
    return reconcile


def query(db_path, sql, params=()):
    con = sqlite3.connect(db_path)
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


# questions answered in SQL (Module 3 Activity 2 Task 5)
SQL_BY_CLASS = """
SELECT c.class_name,
       COUNT(*) AS n_permits,
       ROUND(AVG(julianday(l.issued_date) - julianday(l.applied_date)), 1) AS avg_days
FROM land_use_permit AS l
JOIN permit_class AS c ON l.class_id = c.class_id
WHERE l.applied_date IS NOT NULL AND l.issued_date IS NOT NULL AND l.issued_date >= l.applied_date
GROUP BY c.class_name
ORDER BY avg_days DESC;
"""

SQL_JOIN_COUNTS = """
SELECT
  (SELECT COUNT(*) FROM land_use_permit) AS land_use_rows,
  (SELECT COUNT(*) FROM building_permit) AS building_rows,
  (SELECT COUNT(*) FROM land_use_permit l JOIN building_permit b ON b.related_mup = l.permit_num) AS inner_rows,
  (SELECT COUNT(*) FROM land_use_permit l LEFT JOIN building_permit b ON b.related_mup = l.permit_num) AS left_rows,
  (SELECT COUNT(*) FROM land_use_permit l LEFT JOIN building_permit b ON b.related_mup = l.permit_num
   WHERE b.bp_permit_num IS NULL) AS land_use_without_building;
"""
