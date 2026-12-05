import sqlite3

import numpy as np
import pandas as pd
import pytest
from conftest import ACCESS

from permits import analysis, clean, database


@pytest.fixture
def cleaned(raw):
    return clean.clean_land_use(raw, ACCESS)


@pytest.fixture
def db(cleaned, tmp_path):
    bp_raw = pd.DataFrame({"permitnum": ["6000001-CN", "6000002-CN", "6000003-CN"],
                           "relatedmup": ["3000001-LU", "3000001-LU", "9999999-LU"]})
    bp = clean.clean_building(bp_raw, cleaned["PermitNum"])
    path = tmp_path / "test.db"
    reconcile = database.build_database(cleaned, bp, path)
    return path, reconcile


def test_all_land_use_rows_loaded(db, cleaned):
    _, reconcile = db
    lu = reconcile.set_index("Table").loc["land_use_permit"]
    assert lu["Loaded rows"] == lu["Source rows"] == len(cleaned)


def test_unmatched_building_permit_not_loaded(db):
    _, reconcile = db
    assert reconcile.set_index("Table").loc["building_permit", "Loaded rows"] == 2


def test_foreign_key_is_enforced(db):
    path, _ = db
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO building_permit (bp_permit_num, related_mup) VALUES ('X', 'NOT-A-PERMIT')")


def test_one_to_many_join_counts(db, cleaned):
    path, _ = db
    j = database.query(path, database.SQL_JOIN_COUNTS).iloc[0]
    assert j["inner_rows"] == 2                                   # one land use permit, two building permits
    assert j["left_rows"] == len(cleaned) - 1 + 2                 # the matched permit appears twice
    assert j["land_use_without_building"] == len(cleaned) - 1


def test_sql_matches_pandas(db, cleaned):
    path, _ = db
    sql = database.query(path, database.SQL_BY_CLASS).set_index("class_name")["avg_days"]
    pd_avg = cleaned.dropna(subset=["ProcessingDays"]).groupby("PermitClass")["ProcessingDays"].mean()
    assert np.allclose(sql.sort_index(), pd_avg.reindex(sql.index).sort_index().round(1))


def test_kaplan_meier_textbook_example():
    # durations 1..5, the 3rd is censored: S = 4/5, 3/5, (3/5)(1/2), 0
    km = analysis.kaplan_meier([1, 2, 3, 4, 5], [1, 1, 0, 1, 1])
    assert np.allclose(km["survival"].to_numpy(), [0.8, 0.6, 0.3, 0.0])
    assert analysis.km_median(km) == 4


def test_kaplan_meier_without_censoring_equals_simple_median():
    x = np.array([10, 20, 30, 40, 50])
    km = analysis.kaplan_meier(x, np.ones(5))
    assert analysis.km_median(km) == np.median(x)


def test_survival_data_uses_waiting_and_excludes_stopped(cleaned):
    s = analysis.survival_data(cleaned, ACCESS).set_index("PermitNum")
    assert s.loc["3000007-LU", "event"] == 0                      # in review -> censored
    assert s.loc["3000007-LU", "duration"] == (pd.Timestamp(ACCESS) - pd.Timestamp("2020-01-01")).days
    assert "3000008-LU" not in s.index                            # withdrawn -> not included


def test_group_summary(cleaned):
    s = analysis.group_summary(cleaned, "PermitClass", small=3)
    assert s.loc["Single Family/Duplex", "median"] == 100
    assert bool(s.loc["Single Family/Duplex", "small_group"])


def test_trend_check_skips_incomplete_years_and_finds_similar_workload():
    yearly = pd.DataFrame({"applications": [1000, 600, 990, 400],
                           "median_days": [200.0, 250.0, 320.0, 150.0],
                           "pct_issued": [95.0, 92.0, 90.0, 60.0]}, index=[2015, 2016, 2018, 2024])
    t = analysis.trend_check(yearly)
    assert (t["ylow"], t["yhigh"], t["rose"]) == (2015, 2018, True)   # 2024 is ignored: under 80% issued
    assert t["recent"] == [2024]
    assert t["pair"] == (2015, 2018) and t["pair_diff"] == 120          # similar applications, 120 days apart


def test_trend_check_when_no_year_is_complete():
    yearly = pd.DataFrame({"applications": [500, 400], "median_days": [200.0, 250.0],
                           "pct_issued": [50.0, 40.0]}, index=[2024, 2025])
    t = analysis.trend_check(yearly)
    assert t["all_years"] and (t["ylow"], t["yhigh"]) == (2024, 2025)
