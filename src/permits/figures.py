"""Step 5: final figures (at most 6). Each title states the finding and is written from the numbers."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

DARK, LIGHT, GRAY = "#1F3A5F", "#9DB4D0", "#6B7280"
LINESTYLES = ["-", "--", "-.", ":"]


def _save(fig, path, note):
    fig.text(0.01, -0.03, note, fontsize=8, color=GRAY)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_distribution(days, path, source):
    s = days.dropna()
    med, p90 = s.median(), s.quantile(0.9)
    title = f"Half of permits are issued within {med:.0f} days, but 1 in 10 takes more than {p90:.0f} days"
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.hist(s.clip(upper=1500), bins=np.arange(0, 1530, 30), color=DARK)
    for v, label, ls in [(med, "Median", "-"), (p90, "90th percentile", "--")]:
        ax.axvline(v, color="black", linestyle=ls)
        ax.text(v + 12, ax.get_ylim()[1] * 0.9, f"{label}: {v:.0f} days", fontsize=8)
    ax.set_title(title, fontsize=11, loc="left")
    ax.set_xlabel("Days from applied to issued (30-day bins; over 1,500 days put in the last bar)")
    ax.set_ylabel("Permits")
    _save(fig, path, f"{source} Issued permits with valid dates, n = {len(s):,}. "
                     f"{(s > 1500).sum()} permits took over 1,500 days.")
    return title


def fig_by_class(summary, path, source):
    s = summary.drop(index="Unknown", errors="ignore")
    big = s[~s["small_group"]]
    slow, fast = big.index[-1], big.index[0]
    title = (f"{slow} permits take {big.loc[slow, 'median'] - big.loc[fast, 'median']:.0f} days longer "
             f"than {fast} (median)")
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.barh(s.index, s["median"], color=[LIGHT if x else DARK for x in s["small_group"]],
            hatch=["//" if x else "" for x in s["small_group"]], edgecolor="white")
    ax.errorbar(s["median"], range(len(s)), xerr=[s["median"] - s["q1"], s["q3"] - s["median"]],
                fmt="none", ecolor=GRAY, capsize=3)
    for i, (m, n, small, q3) in enumerate(zip(s["median"], s["n"], s["small_group"], s["q3"])):
        ax.text(q3 + 8, i, f"{m:.0f} days (n = {n:,.0f}){'  small group' if small else ''}", va="center", fontsize=8)
    ax.set_xlim(0, s["q3"].max() * 1.5)
    ax.set_title(title, fontsize=11, loc="left")
    ax.set_xlabel("Median days from applied to issued (gray line = middle 50% of permits)")
    _save(fig, path, f"{source} Issued permits with valid dates, n = {s['n'].sum():,.0f}. "
                     "'Unknown' project type not shown. Hatched = fewer than 100 permits.")
    return title


def fig_survival(curves, table, overall_km, overall_naive, path, source):
    overall_km_median = float(overall_km[overall_km["survival"] <= 0.5].index[0])
    title = (f"Counting permits still in review, the typical wait is {overall_km_median:.0f} days, "
             f"not {overall_naive:.0f}")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.step(overall_km.index, overall_km["survival"] * 100, where="post", color="black", linewidth=2.2,
            label=f"All permits (median {overall_km_median:.0f} days)")
    top = table.drop(index="Unknown", errors="ignore").sort_values("n", ascending=False).head(4).index
    for ls, name in zip(LINESTYLES, top):
        km = curves[name]
        ax.step(km.index, km["survival"] * 100, where="post", linestyle=ls, color=DARK, alpha=0.75,
                label=f"{name} (median {table.loc[name, 'median_km']:.0f}, n = {table.loc[name, 'n']:,.0f})")
    ax.axhline(50, color=GRAY, linewidth=0.8)
    ax.set_xlim(0, 1500); ax.set_ylim(0, 100)
    ax.set_xlabel("Days since the application was accepted")
    ax.set_ylabel("% of permits not yet issued")
    ax.set_title(title, fontsize=11, loc="left")
    ax.legend(fontsize=8)
    _save(fig, path, f"{source} Kaplan–Meier estimate. Issued permits and permits still in review "
                     "(counted up to the access date). Stopped permits and 'Unknown' type not shown.")
    return title, overall_km_median


def fig_applications(yearly, trend, path, source, last_full):
    from matplotlib.ticker import MaxNLocator
    f = yearly["applications"]
    peak = int(f.idxmax())
    change = (f.loc[last_full] / f.loc[peak] - 1) * 100
    if trend["rose"]:
        title = (f"The median wait rose from {trend['low']:.0f} days ({trend['ylow']}) to "
                 f"{trend['high']:.0f} days ({trend['yhigh']}), while applications went up and down")
    else:
        title = (f"The median wait fell from {trend['high']:.0f} days ({trend['yhigh']}) to "
                 f"{trend['low']:.0f} days ({trend['ylow']}), while applications went up and down")
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    axes[0].plot(f.index, f.values, marker="o", color=DARK)
    axes[0].annotate(f"Peak: {f.max():,.0f}", (peak, f.max()), textcoords="offset points", xytext=(0, 8),
                     ha="center", fontsize=8)
    axes[0].set_ylim(0, f.max() * 1.2); axes[0].set_ylabel("Applications")
    axes[0].set_title("Applications per year", fontsize=10, loc="left")

    done = yearly["pct_issued"] >= trend["min_issued"]
    axes[1].plot(yearly.index, yearly["median_days"], color=DARK, linewidth=1)
    axes[1].plot(yearly.index[done], yearly["median_days"][done], "o", color=DARK,
                 label="Most permits already issued")
    axes[1].plot(yearly.index[~done], yearly["median_days"][~done], "o", markerfacecolor="white", color=DARK,
                 label=f"Under {trend['min_issued']}% issued yet (median may still rise)")
    axes[1].set_ylim(0, yearly["median_days"].max() * 1.2); axes[1].set_ylabel("Median days to issue")
    axes[1].set_title("Median processing days, by year applied", fontsize=10, loc="left")
    axes[1].set_xlabel("Year applied"); axes[1].legend(fontsize=8, loc="lower left")
    axes[1].xaxis.set_major_locator(MaxNLocator(integer=True))
    fig.suptitle(title, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    _save(fig, path, f"{source} Full years {f.index.min()}–{last_full} only (the current year is incomplete). "
                     "Permits without an applied date are not counted.")
    return title, peak, change


def fig_drilldown(dd, path, source):
    t = dd["table"]
    a, b = dd["a"], dd["b"]
    gap = dd["gap_by_period"]
    if dd["same_direction"]:
        title = f"{a} is slower than {b} in every period"
    else:
        title = f"The gap between {a} and {b} changes between periods"
    x = np.arange(len(t.index))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for off, name, color, hatch in [(-0.2, a, DARK, ""), (0.2, b, LIGHT, "//")]:
        ax.bar(x + off, t["median"][name], width=0.4, color=color, hatch=hatch, edgecolor="white", label=name)
        for xi, m, n in zip(x + off, t["median"][name], t["count"][name]):
            ax.text(xi, m + 5, f"{m:.0f}\nn={n:,.0f}", ha="center", fontsize=7)
    ax.set_xticks(x, [f"{p}\n(gap {g:+.0f} days)" for p, g in zip(t.index, gap)])
    ax.set_ylabel("Median days from applied to issued")
    ax.set_ylim(0, t["median"].max().max() * 1.25)
    ax.set_title(title, fontsize=11, loc="left")
    ax.legend(fontsize=8)
    _save(fig, path, f"{source} Issued permits with valid dates. Period = year the application was accepted.")
    return title
