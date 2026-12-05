# Defense notes (for practice, not part of the report)

The rubric says I must "explain and modify code live." These are likely questions and where the answer is.

## Questions about decisions

| Question | Short answer | Evidence |
|---|---|---|
| Why the median and not the mean? | Processing days are right-skewed; a few permits take years and pull the mean up. | Report Finding 1 (skew), `analysis.describe()` |
| Why remove $0 and $1 costs but keep very slow permits? | $0/$1 are placeholders, not real costs. Slow permits are real projects; removing them would make SDCI look faster. | `clean.clean_land_use()`, `reports/cleaning_log.csv` |
| Why is the survival median higher? | Issued-only data leaves out permits still waiting (survivorship bias). Kaplan–Meier counts them for the time they have waited so far. | `analysis.survival_data()`, Figure 3 |
| Why are stopped permits left out of the survival analysis? | They will never be issued, so they don't have a "time to issue". Counting them as waiting would make the wait look endless. | Docstring of `survival_data()` |
| Why not use design review? | PermitTypeDesc is filled for very few measurable permits. | Report "Limits", `analysis.review_type_coverage()` |
| Is the Multifamily gap real? | Checked by period (Simpson's paradox check), and the median is not driven by outliers. | `analysis.period_drilldown()`, Figure 4 |
| Does project type cause the delay? | No causal claim. It is linked to longer waits; size and complexity are likely lurking variables. | Report "Limits" |
| Why a composite primary key in building_permit? | One building permit can list more than one land use permit. | `database.SCHEMA` |
| How do you know the results are reproducible? | Dated snapshot, pinned packages, fixed seed, one command, tests. | README |
| How do you protect the token? | Read from an environment variable only; never in code. | `acquire.get_token()` |

## Small live changes you should be able to make

1. **Change the small-group limit from 100 to 50:** `SMALL_GROUP` in `src/permits/config.py`, then `python run_pipeline.py`.
2. **Compare two other project types in the drill-down:** in `run_pipeline.py`, change `analysis.period_drilldown(lu)` to `analysis.period_drilldown(lu, a="Commercial", b="Single Family/Duplex")`.
3. **Change the periods:** `bins=[2004, 2012, 2019, 2100]` in `analysis.period_drilldown()`.
4. **Add a test:** copy one in `tests/test_clean.py` and change the expected value, then `python -m pytest -q`.
5. **Change a figure title or colour:** `src/permits/figures.py`.

Practise each one once before the presentation, and run the tests after every change.
