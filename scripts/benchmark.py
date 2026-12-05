"""Performance check on bigger data (Module 4 Activity 2): original vs optimized cleaning at 1x and 10x,
plus the analysis step. Also checks that both versions give identical results.

    python scripts/benchmark.py
Output: reports/benchmark.csv
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from permits import acquire, analysis, clean, config  # noqa: E402


def median_time(func, runs=5):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        func()
        times.append(time.perf_counter() - start)
    return float(np.median(times))


def scale_up(df, m, seed=config.SEED):
    if m == 1:
        return df
    big = df.sample(n=len(df) * m, replace=True, random_state=seed).reset_index(drop=True)
    big["permitnum"] = big["permitnum"] + "_" + big.index.astype(str)   # keep copies from being removed as duplicates
    return big


def main():
    path = acquire.latest_snapshot(config.LAND_USE_PREFIX)
    access = acquire.snapshot_date(path)
    raw = acquire.load_snapshot(path, config.REQUIRED_LAND_USE_FIELDS)
    rows = []
    for m in (1, 10):
        d = scale_up(raw, m)
        fast = clean.clean_land_use(d, access, fast=True)
        pd.testing.assert_frame_equal(fast, clean.clean_land_use(d, access, fast=False))
        rows.append({"Size": f"{m}x", "Rows": len(d),
                     "Clean, original (s)": median_time(lambda: clean.clean_land_use(d, access, fast=False)),
                     "Clean, optimized (s)": median_time(lambda: clean.clean_land_use(d, access, fast=True)),
                     "Analysis (s)": median_time(lambda: (analysis.group_summary(fast, "PermitClass"),
                                                          analysis.survival_by_group(analysis.survival_data(fast, access)))),
                     "Results identical": True})
    table = pd.DataFrame(rows)
    table["Speedup (clean)"] = (table["Clean, original (s)"] / table["Clean, optimized (s)"]).round(2)
    table.to_csv(config.REPORTS / "benchmark.csv", index=False)
    print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
