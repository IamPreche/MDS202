"""Step 4: analysis (Module 3 Activity 3 and Module 4 Activity 1), plus the extension:
survival analysis that also counts the permits still waiting."""
import numpy as np
import pandas as pd

from . import config


def describe(x):
    x = pd.Series(x).dropna()
    q1, q3 = x.quantile([0.25, 0.75])
    return {"n": len(x), "mean": x.mean(), "median": x.median(), "sd": x.std(ddof=1),
            "q1": q1, "q3": q3, "iqr": q3 - q1, "p90": x.quantile(0.9), "max": x.max(),
            "skew": x.skew()}


def group_summary(df, group, value="ProcessingDays", small=config.SMALL_GROUP):
    """n, median, IQR and outliers per group, sorted by median."""
    d = df[df[value].notna()]
    rows = {}
    for name, x in d.groupby(group)[value]:
        s = describe(x)
        upper = s["q3"] + 1.5 * s["iqr"]
        lower = s["q1"] - 1.5 * s["iqr"]
        s["outliers_high"] = int((x > upper).sum())
        s["outliers_low"] = int((x < lower).sum())
        rows[name] = s
    out = pd.DataFrame(rows).T.sort_values("median")
    out["small_group"] = out["n"] < small
    return out


def review_type_coverage(df):
    """How many measurable permits have a design review value (PermitTypeDesc)."""
    measurable = df[df["ProcessingDays"].notna()]
    filled = measurable["PermitTypeDesc"].notna()
    return {"measurable": len(measurable), "with_review_type": int(filled.sum()),
            "pct": filled.mean() * 100 if len(measurable) else 0.0}


def yearly(df, access_date):
    """Applications and median days per full year applied (the current year is incomplete)."""
    last_full = pd.Timestamp(access_date).year - 1
    d = df[(df["AppliedYear"] >= 2005) & (df["AppliedYear"] <= last_full)]
    y = d.groupby("AppliedYear").agg(applications=("PermitNum", "count"),
                                     with_issue_date=("ProcessingDays", "count"),
                                     median_days=("ProcessingDays", "median"))
    y.index = y.index.astype(int)
    y["pct_issued"] = y["with_issue_date"] / y["applications"] * 100
    return y


def trend_check(yearly, min_issued=80, similar=0.05):
    """How the median wait changed over the years, using only years where at least `min_issued`% of
    permits already have an issued date (recent years are still missing their slow permits).
    Also finds two such years with about the same number of applications but the biggest
    difference in median days, to check whether workload alone explains the change."""
    done = yearly[yearly["pct_issued"] >= min_issued]
    all_years = done.empty                      # no year is complete enough: use every year, and say so
    if all_years:
        done, min_issued = yearly, 0
    recent = [int(y) for y in yearly.index if yearly.loc[y, "pct_issued"] < min_issued]
    ylow, yhigh = int(done["median_days"].idxmin()), int(done["median_days"].idxmax())
    pair, best = None, 0
    years = list(done.index)
    for i, y1 in enumerate(years):
        for y2 in years[i + 1:]:
            a1, a2 = done.loc[y1, "applications"], done.loc[y2, "applications"]
            if abs(a1 - a2) / max(a1, a2) <= similar:
                diff = abs(done.loc[y1, "median_days"] - done.loc[y2, "median_days"])
                if diff > best:
                    best, pair = diff, (int(y1), int(y2))
    return {"ylow": ylow, "low": done.loc[ylow, "median_days"], "yhigh": yhigh,
            "high": done.loc[yhigh, "median_days"], "rose": ylow < yhigh, "recent": recent,
            "pair": pair, "pair_diff": best, "min_issued": min_issued, "all_years": all_years}


def period_drilldown(df, a="Multifamily", b="Single Family/Duplex"):
    """Is the gap between two project types there in every period? (Simpson's paradox check)"""
    two = df[df["PermitClass"].isin([a, b]) & df["ProcessingDays"].notna()].copy()
    two["Period"] = pd.cut(two["AppliedYear"], bins=[2004, 2012, 2019, 2100],
                           labels=["2005–2012", "2013–2019", "2020 and later"])
    table = two.pivot_table(index="Period", columns="PermitClass", values="ProcessingDays",
                            aggfunc=["median", "count"], observed=True)
    gap = table["median"][a] - table["median"][b]
    overall = two.groupby("PermitClass")["ProcessingDays"].median()
    return {"table": table, "gap_by_period": gap, "gap_overall": overall[a] - overall[b],
            "a": a, "b": b, "same_direction": bool((gap > 0).all() or (gap < 0).all())}


# ------------------------------------------------------------------ extension: survival analysis
def survival_data(df, access_date):
    """One row per permit with an applied date:
    * issued permits: duration = processing days, event = 1
    * permits still in review: duration = days waited so far (to the access date), event = 0 (censored)
    Not included: stopped permits that were never issued (they will never be issued), and permits
    whose status says issued/finished but have no issued date (their duration is unknown)."""
    access = pd.Timestamp(access_date)
    d = df[df["AppliedDate"].notna() & ~df["DateIssue"]].copy()
    issued = d["ProcessingDays"].notna()
    waiting = d["IssuedDate"].isna() & (d["StatusGroup"] == "In Review")
    d = d[issued | waiting].copy()
    d["event"] = d["ProcessingDays"].notna().astype(int)
    d["duration"] = np.where(d["event"] == 1, d["ProcessingDays"], (access - d["AppliedDate"]).dt.days)
    return d[["PermitNum", "PermitClass", "AppliedYear", "duration", "event"]]


def kaplan_meier(duration, event):
    """Kaplan–Meier estimate: S(t) = share of permits still not issued after t days.
    At each time t with issued permits: S(t) = S(previous) × (1 − issued at t / permits still waiting at t)."""
    d = pd.DataFrame({"t": np.asarray(duration, float), "e": np.asarray(event, int)})
    counts = d.groupby("t")["e"].agg(issued="sum", total="count").sort_index()
    at_risk = len(d) - counts["total"].cumsum().shift(fill_value=0)
    counts["at_risk"] = at_risk
    counts["survival"] = (1 - counts["issued"] / counts["at_risk"]).cumprod()
    return counts[counts["issued"] > 0][["at_risk", "issued", "survival"]]


def km_median(km):
    """Smallest time when at least half of the permits have been issued (S(t) <= 0.5)."""
    reached = km[km["survival"] <= 0.5]
    return float(reached.index[0]) if len(reached) else float("nan")


def survival_by_group(sdata, group="PermitClass", min_n=config.SMALL_GROUP):
    rows, curves = {}, {}
    for name, g in sdata.groupby(group):
        if len(g) < min_n:
            continue
        km = kaplan_meier(g["duration"], g["event"])
        curves[name] = km
        issued = g.loc[g["event"] == 1, "duration"]
        rows[name] = {"n": len(g), "still_waiting": int((g["event"] == 0).sum()),
                      "median_issued_only": issued.median(), "median_km": km_median(km)}
    table = pd.DataFrame(rows).T.sort_values("median_km")
    table["difference"] = table["median_km"] - table["median_issued_only"]
    return table, curves


# ------------------------------------------------------------------ sampling (Module 3 Activity 3 Part D)
def sampling_simulation(values, sizes=(10, 100, 1000), reps=2000, seed=config.SEED):
    rng = np.random.default_rng(seed)
    pop = np.asarray(pd.Series(values).dropna())
    rows = []
    for n in sizes:
        means = np.array([rng.choice(pop, size=n, replace=False).mean() for _ in range(reps)])
        rows.append({"n": n, "mean_of_means": means.mean(), "sd_of_means": means.std(ddof=1),
                     "population_mean": pop.mean(), "sd_over_sqrt_n": pop.std() / np.sqrt(n)})
    return pd.DataFrame(rows)
