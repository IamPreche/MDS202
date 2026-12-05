"""Run the whole project from start to finish:

    python run_pipeline.py            # use the saved raw snapshots in data/raw/
    python run_pipeline.py --refresh  # download new snapshots (needs SEATTLE_APP_TOKEN)

Outputs: data/interim, data/processed, db/permits.db, reports/figures, reports/final_report.md/.html
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from permits import acquire, analysis, clean, config, database, figures, report  # noqa: E402


def step(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main(refresh=False):
    for folder in [config.RAW, config.INTERIM, config.PROCESSED, config.DB_DIR, config.FIGURES]:
        folder.mkdir(parents=True, exist_ok=True)

    # 1. acquire (or reuse the dated snapshot)
    step("1/6 Getting raw data")
    lu_path = acquire.get_snapshot(config.LAND_USE_ID, config.LAND_USE_QUERY, config.LAND_USE_PREFIX, refresh)
    bp_path = acquire.get_snapshot(config.BUILDING_ID, config.BUILDING_QUERY, config.BUILDING_PREFIX, refresh)
    access_date = acquire.snapshot_date(lu_path)
    lu_raw = acquire.load_snapshot(lu_path, config.REQUIRED_LAND_USE_FIELDS)
    bp_raw = acquire.load_snapshot(bp_path, config.REQUIRED_BUILDING_FIELDS)
    print(f"    {lu_path.name}: {lu_raw.shape} | {bp_path.name}: {bp_raw.shape}")

    # 2. clean and validate
    step("2/6 Cleaning and validating")
    lu = clean.clean_land_use(lu_raw, access_date, fast=True)
    clean.validate_clean(lu)
    log = clean.cleaning_log(lu_raw, lu)
    bp = clean.clean_building(bp_raw, lu["PermitNum"])
    lu_raw[[c for c in clean.RENAME if c in lu_raw.columns]].to_csv(
        config.INTERIM / f"land_use_parsed_{access_date}.csv", index=False)
    lu.to_csv(config.PROCESSED / f"land_use_clean_{access_date}.csv", index=False)
    bp.to_csv(config.PROCESSED / f"building_permits_clean_{access_date}.csv", index=False)
    log.to_csv(config.REPORTS / "cleaning_log.csv", index=False)
    print(log.to_string(index=False))

    # 3. database
    step("3/6 Building the database")
    db_path = config.DB_DIR / "permits.db"
    reconcile = database.build_database(lu, bp, db_path)
    reconcile.to_csv(config.REPORTS / "database_reconciliation.csv", index=False)
    joins = database.query(db_path, database.SQL_JOIN_COUNTS)
    sql_by_class = database.query(db_path, database.SQL_BY_CLASS)
    print(reconcile.to_string(index=False))

    # 4. analysis
    step("4/6 Analysing")
    days = lu["ProcessingDays"].dropna()
    by_class = analysis.group_summary(lu, "PermitClass")
    yearly = analysis.yearly(lu, access_date)
    trend = analysis.trend_check(yearly)
    dd = analysis.period_drilldown(lu)
    coverage = analysis.review_type_coverage(lu)
    sdata = analysis.survival_data(lu, access_date)
    overall_km = analysis.kaplan_meier(sdata["duration"], sdata["event"])
    surv_table, curves = analysis.survival_by_group(sdata)
    rel = lu[["EstProjectCost", "ProcessingDays"]].dropna()
    r_cost = np.log10(rel["EstProjectCost"]).corr(rel["ProcessingDays"])
    sim = analysis.sampling_simulation(days)

    # SQL and pandas must agree (Module 3 Activity 2 Task 7)
    pd_avg = lu[lu["ProcessingDays"].notna()].groupby("PermitClass")["ProcessingDays"].mean().round(1)
    sql_avg = sql_by_class.set_index("class_name")["avg_days"]
    assert (pd_avg.reindex(sql_avg.index) - sql_avg).abs().max() <= 0.1, "SQL and pandas results differ"

    for name, table in {"summary_by_project_type": by_class, "yearly": yearly,
                        "survival_by_project_type": surv_table, "sampling_simulation": sim,
                        "sql_avg_by_class": sql_by_class, "join_counts": joins}.items():
        table.to_csv(config.REPORTS / f"{name}.csv")

    # 5. figures
    step("5/6 Drawing figures")
    source = f"Source: City of Seattle Open Data, Land Use Permits (SDCI), accessed {access_date}."
    last_full = int(yearly.index.max())
    F = config.FIGURES
    log_rows = []
    t1 = figures.fig_distribution(days, F / "fig1_waiting_time.png", source)
    log_rows.append(["Fig 1", t1, "Histogram with median and 90th percentile", "Main question"])
    t2 = figures.fig_by_class(by_class, F / "fig2_by_project_type.png", source)
    log_rows.append(["Fig 2", t2, "Sorted bar chart of medians with IQR", "1. Which project types take longest?"])
    t3, km_med = figures.fig_survival(curves, surv_table, overall_km, days.median(), F / "fig3_survival.png", source)
    log_rows.append(["Fig 3", t3, "Kaplan–Meier survival curves", "2. Counting permits still waiting (extension)"])
    t4 = figures.fig_drilldown(dd, F / "fig4_drilldown.png", source)
    log_rows.append(["Fig 4", t4, "Grouped bar chart by period", "1. Is the project type gap real?"])
    t5, peak, change = figures.fig_applications(yearly, trend, F / "fig5_applications.png", source, last_full)
    log_rows.append(["Fig 5", t5, "Two line graphs (applications, median days)", "3. How have the workload and the wait changed?"])
    pd.DataFrame(log_rows, columns=["Figure", "Finding (title)", "Chart type", "Question"]).to_csv(
        config.REPORTS / "figure_log.csv", index=False)

    # 6. report
    step("6/6 Writing the report")
    big = by_class.drop(index="Unknown", errors="ignore")
    big = big[~big["small_group"]]
    R = {"access_date": access_date, "raw_rows": len(lu_raw), "n_days": len(days),
         "n_waiting": int((sdata["event"] == 0).sum()), "days": analysis.describe(days),
         "slow": big.index[-1], "fast": big.index[0], "med_slow": big["median"].iloc[-1],
         "med_fast": big["median"].iloc[0], "km_median": km_med, "survival_table": surv_table,
         "drilldown": dd, "coverage": coverage, "peak_year": peak, "change": change,
         "last_full": last_full, "trend": trend, "yearly": yearly, "r_cost": r_cost, "pct_valid": len(days) / len(lu) * 100}
    md = report.build_report(R)
    (config.REPORTS / "final_report.md").write_text(md, encoding="utf-8")
    html = report.to_html(md, config.REPORTS)
    if html:
        (config.REPORTS / "final_report.html").write_text(html, encoding="utf-8")
    step(f"Done. Median {days.median():.0f} days (issued only), {km_med:.0f} days (counting permits still waiting).")
    return R


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="download new raw snapshots from the API")
    main(parser.parse_args().refresh)
