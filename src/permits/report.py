"""Step 6: the final report. Every number is filled in from the results, so the report
always matches the code."""
import base64
import re


def _strength(r):
    r = abs(r)
    return "very weak" if r < 0.1 else "weak" if r < 0.4 else "moderate" if r < 0.6 else "strong"


def build_report(R):
    dd = R["drilldown"]
    gap_text = ", ".join(f"{p}: {g:+.0f} days" for p, g in dd["gap_by_period"].items())
    cov = R["coverage"]
    surv = R["survival_table"]
    biggest_shift = surv["difference"].idxmax()
    r = R["r_cost"]
    if abs(r) < 0.4:
        cost_text = (f"Project cost is only {_strength(r)}ly related to processing time (r = {r:.2f} with log cost), "
                     "so cost alone does not tell how long a permit will take.")
    else:
        cost_text = (f"Project cost is {_strength(r)}ly related to processing time (r = {r:.2f} with log cost): "
                     "more expensive projects tend to take longer, but this does not mean cost causes the delay.")
    t = R["trend"]
    if t["rose"]:
        trend_text = f"rose from {t['low']:.0f} days ({t['ylow']}) to {t['high']:.0f} days ({t['yhigh']})"
    else:
        trend_text = f"fell from {t['high']:.0f} days ({t['yhigh']}) to {t['low']:.0f} days ({t['ylow']})"
    scope_text = ("Looking at all years (in every year many permits are still waiting, so these medians may change)"
                  if t["all_years"] else
                  f"Looking only at years where at least {t['min_issued']}% of permits are already issued")
    yr = R["yearly"]
    if t["pair"] and t["pair_diff"] >= 30:
        y1, y2 = t["pair"]
        pair_text = (f"For example, {y1} and {y2} had about the same number of applications "
                     f"({yr.loc[y1, 'applications']:,.0f} and {yr.loc[y2, 'applications']:,.0f}), but the median was "
                     f"{yr.loc[y1, 'median_days']:.0f} vs {yr.loc[y2, 'median_days']:.0f} days, so the number of "
                     "applications alone does not explain the change. ")
    else:
        pair_text = ""
    recent_text = (f"Recent years ({', '.join(map(str, t['recent']))}) still have many permits waiting, so their "
                   "medians may still rise." if t["recent"] else "")
    if cov["pct"] < 30:
        review_text = (f"the design review column (PermitTypeDesc) is filled for only {cov['pct']:.1f}% of the measurable "
                       f"permits ({cov['with_review_type']:,} of {cov['measurable']:,}), so I could not test whether "
                       "design review explains the waiting time.")
    else:
        review_text = (f"the design review column (PermitTypeDesc) is filled for {cov['pct']:.1f}% of the measurable "
                       "permits. I did not include it in this report, so its effect is not tested here.")

    md = f"""# How long does a Seattle land use permit take?
*Final project report · MDS202 · Fritzie T. Nuñez · Data accessed {R['access_date']}*

## Context and decision
Before a big building project can start in Seattle, it needs a land use permit from the Seattle Department of Construction & Inspections (SDCI). While the permit is in review, the project cannot move forward, so a long wait costs the applicant money and delays new housing.

**Decision-maker:** an SDCI manager who plans the permit review work.
**Decision:** where to focus staff or process changes to shorten waiting time, and what waiting time to tell applicants.

## Question
**How long does it take for a Seattle land use permit to get issued, and does it differ by project type?**

Sub-questions: (1) Which project types take the longest? (2) What happens to the answer when I also count the permits that are still waiting? (3) How have the number of applications and the waiting time changed over the years?

## Data and method
* **Data:** Land Use Permits from the City of Seattle Open Data portal (SDCI), {R['raw_rows']:,} records, accessed {R['access_date']} through the API and saved as a dated snapshot. Building Permits were linked through the RelatedMup column.
* **Pipeline:** download → clean (placeholders and impossible values removed, one duplicate removed) → SQLite database with primary and foreign keys → analysis → figures → this report. It runs with one command and is checked by automatic tests.
* **Measure:** processing days = issued date − applied date. {R['n_days']:,} permits have a valid value.
* **Extension:** survival analysis (Kaplan–Meier), so the {R['n_waiting']:,} permits still in review are also counted.

## Findings

**1. Half of the issued permits were issued within {R['days']['median']:.0f} days, but 1 in 10 took more than {R['days']['p90']:.0f} days.**
The waiting time is strongly right-skewed (skew {R['days']['skew']:.1f}), so the mean ({R['days']['mean']:.0f} days) is higher than what a typical applicant waits. I use the median.

![Figure 1](figures/fig1_waiting_time.png)

**2. {R['slow']} permits take the longest of the large project types; {R['fast']} is the fastest.**
The medians are {R['med_slow']:.0f} and {R['med_fast']:.0f} days. Groups with fewer than 100 permits, like Vacant Land, are marked because their median can change a lot with only a few permits.

![Figure 2](figures/fig2_by_project_type.png)

**3. Counting the permits still waiting makes the typical wait longer (extension).**
If I only look at issued permits, the median is {R['days']['median']:.0f} days. When I also count the {R['n_waiting']:,} permits still in review for as long as they have waited so far, the median becomes **{R['km_median']:.0f} days**. The difference is largest for {biggest_shift} ({surv.loc[biggest_shift, 'difference']:+.0f} days). Looking only at issued permits is a form of survivorship bias, because the slowest permits have not "survived" to an issued date yet.

![Figure 3](figures/fig3_survival.png)

**4. The {dd['a']} vs {dd['b']} gap {'is there in every period' if dd['same_direction'] else 'changes between periods'}.**
Overall, {dd['a']} takes {dd['gap_overall']:.0f} days longer (median). By the period when the application was accepted: {gap_text}. {'So the gap is not caused by the two types being applied in different years. It is more likely about the projects themselves: multifamily buildings are bigger and more complex.' if dd['same_direction'] else 'So part of the gap comes from when the permits were applied, not only from the project type.'}

![Figure 4](figures/fig4_drilldown.png)

**5. The waiting time changed over the years{', and the workload alone does not explain it' if pair_text else ''}.**
{" ".join(x for x in [f"Applications peaked in {R['peak_year']} and were {abs(R['change']):.0f}% {'lower' if R['change'] < 0 else 'higher'} by {R['last_full']}.", f"{scope_text}, the median wait {trend_text}.", pair_text.strip(), recent_text, cost_text] if x)}

![Figure 5](figures/fig5_applications.png)

## Limits: what the data cannot show
* **Survivorship bias:** only {R['pct_valid']:.0f}% of permits have both dates. The survival analysis helps, but it assumes that permits still waiting are like issued permits that waited as long. Stopped permits that were never issued (canceled, withdrawn, expired) are not included, because they will never get an issued date.
* **Applied date:** it is when SDCI accepted the application as complete, not the first submission, so applicants wait longer than shown.
* **Design review:** {review_text}
* **No causal claims:** these are patterns in the data. Project type is linked to longer waits, but it does not prove that the type itself causes the delay.
* **Privacy:** the data has addresses and exact locations, and many permits are for single family homes, so a record can point to a real person even without a name. I only report summaries by group, not individual permits. The data is Public Domain.

## Recommendation
1. **Tell applicants a range, not an average:** half of issued permits took up to {R['days']['median']:.0f} days and 3 in 4 up to {R['days']['q3']:.0f} days, and permits still in review suggest the real typical wait is closer to {R['km_median']:.0f} days.
2. **Look first at {R['slow']} permits.** They are common and slow, so shortening them would help the most applicants and new housing.
3. **Fill in the design review field and record the review steps** (correction cycles, applicant response time). Then the next analysis can show which step causes the delay.
"""
    return md


def embed_images(md, folder):
    def repl(m):
        data = base64.b64encode((folder / m.group(1)).read_bytes()).decode()
        return f"](data:image/png;base64,{data})"
    return re.sub(r"\]\((figures/[^)]+)\)", repl, md)


def to_html(md, folder):
    try:
        import markdown
    except ImportError:
        return None
    body = markdown.markdown(embed_images(md, folder), extensions=["tables"])
    style = ("<style>body{font-family:Arial,sans-serif;max-width:820px;margin:auto;padding:16px;"
             "line-height:1.55;color:#1f2937} img{max-width:100%} h1{color:#1F3A5F}</style>")
    return f"<html><head><meta charset='utf-8'><title>Final report</title>{style}</head><body>{body}</body></html>"
