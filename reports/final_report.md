# How long does a Seattle land use permit take?
*Final project report · MDS202 · Fritzie T. Nuñez · Data accessed 2026-11-16*

## Context and decision
Before a big building project can start in Seattle, it needs a land use permit from the Seattle Department of Construction & Inspections (SDCI). While the permit is in review, the project cannot move forward, so a long wait costs the applicant money and delays new housing.

**Decision-maker:** an SDCI manager who plans the permit review work.
**Decision:** where to focus staff or process changes to shorten waiting time, and what waiting time to tell applicants.

## Question
**How long does it take for a Seattle land use permit to get issued, and does it differ by project type?**

Sub-questions: (1) Which project types take the longest? (2) What happens to the answer when I also count the permits that are still waiting? (3) Has the number of applications changed over the years?

## Data and method
* **Data:** Land Use Permits from the City of Seattle Open Data portal (SDCI), 24,692 records, accessed 2026-11-16 through the API and saved as a dated snapshot. Building Permits were linked through the RelatedMup column.
* **Pipeline:** download → clean (placeholders and impossible values removed, one duplicate removed) → SQLite database with primary and foreign keys → analysis → figures → this report. It runs with one command and is checked by automatic tests.
* **Measure:** processing days = issued date − applied date. 12,552 permits have a valid value.
* **Extension:** survival analysis (Kaplan–Meier), so the 738 permits still in review are also counted.

## Findings

**1. Half of the issued permits were issued within 243 days, but 1 in 10 took more than 641 days.**
The waiting time is strongly right-skewed (skew 4.7), so the mean (341 days) is higher than what a typical applicant waits. I use the median.

![Figure 1](figures/fig1_waiting_time.png)

**2. Multifamily permits take the longest of the large project types; Single Family/Duplex is the fastest.**
The medians are 266 and 218 days. Groups with fewer than 100 permits, like Vacant Land, are marked because their median can change a lot with only a few permits.

![Figure 2](figures/fig2_by_project_type.png)

**3. Counting the permits still waiting makes the typical wait longer (extension).**
If I only look at issued permits, the median is 243 days. When I also count the 738 permits still in review for as long as they have waited so far, the median becomes **252 days**. The difference is largest for Industrial (+30 days). Looking only at issued permits is a form of survivorship bias, because the slowest permits have not "survived" to an issued date yet.

![Figure 3](figures/fig3_survival.png)

**4. The Multifamily vs Single Family/Duplex gap is there in every period.**
Overall, Multifamily takes 48 days longer (median). By the period when the application was accepted: 2005–2012: +22 days, 2013–2019: +64 days, 2020 and later: +92 days. So the gap is not caused by the two types being applied in different years. It is more likely about the projects themselves: multifamily buildings are bigger and more complex.

![Figure 4](figures/fig4_drilldown.png)

**5. The workload changes with the building cycle.**
Applications peaked in 2007 and were 70% lower by 2025. Project cost is only weakly related to processing time (r = 0.22 with log cost), so cost alone does not tell how long a permit will take.

![Figure 5](figures/fig5_applications.png)

## Limits: what the data cannot show
* **Survivorship bias:** only 51% of permits have both dates. The survival analysis helps, but it assumes that permits still waiting are like issued permits that waited as long. Stopped permits that were never issued (canceled, withdrawn, expired) are not included, because they will never get an issued date.
* **Applied date:** it is when SDCI accepted the application as complete, not the first submission, so applicants wait longer than shown.
* **Design review:** the design review column (PermitTypeDesc) is filled for only 0.0% of the measurable permits (0 of 12,552), so I could not test whether design review explains the waiting time.
* **No causal claims:** these are patterns in the data. Project type is linked to longer waits, but it does not prove that the type itself causes the delay.
* **Privacy:** the data has addresses and exact locations, and many permits are for single family homes, so a record can point to a real person even without a name. I only report summaries by group, not individual permits. The data is Public Domain.

## Recommendation
1. **Tell applicants a range, not an average:** half of issued permits took up to 243 days and 3 in 4 up to 390 days, and permits still in review suggest the real typical wait is closer to 252 days.
2. **Look first at Multifamily permits.** They are common and slow, so shortening them would help the most applicants and new housing.
3. **Fill in the design review field and record the review steps** (correction cycles, applicant response time). Then the next analysis can show which step causes the delay.
