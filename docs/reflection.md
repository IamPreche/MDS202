# Reflection

> **Draft:** read it, change anything that is not true for you, and add your own experience. The rubric gives the highest score to reflection that is "specific, honest, and insightful."

**1. The decision that mattered most**

The most important decision was to keep the very slow permits instead of removing them as outliers. In Module 3 the IQR rule flagged many permits, and removing them would have made the median and the mean look much better. But when I checked their context, they were real projects that really took that long. In the final project I went further. I saw that the permits still in review were also missing from my results, so my median was too low. The survival analysis showed how much the typical wait changes when those permits are counted. This taught me that a missing value is not always random, and that "who is missing from the data?" should be one of my first questions.

**2. A mistake I found and what I learned**

In Module 2, my "10 most expensive projects" were only 999 dollars. The costs were written with commas, like 1,000,000, and `pd.to_numeric(..., errors="coerce")` turned them into missing values without any error. The same problem made my Module 2 Activity 1 total for housing units too low. Now I check how many values were lost after every conversion, and there is a test for it (`test_commas_in_numbers`). I learned that "no error" does not mean "correct".

**3. A plan that the data changed**

I planned to explain why Multifamily permits are slower with design review. When I ran it, the design review column was empty for almost all permits with a processing time, so the comparison showed 0% vs 0%. Instead of hiding it, I changed the drill-down to a check by period, and I wrote the gap in the data as a limitation. Next time I will check how complete a column is before I build a question on it.

**4. What measuring taught me about performance**

I expected date parsing and the simulation loop to be the slowest parts. The profile showed that reading the raw JSON and converting numbers through text were the real bottlenecks, and that category types made my pipeline slower, not faster. Now I measure before I optimize, and I keep an optimization only if the results stay identical.

**5. Reproducibility**

At first my notebooks only worked on my own Google Drive, because the paths were written for my folders. For the final project I used paths relative to the project folder, a dated raw snapshot, pinned package versions, a fixed random seed and one command that runs everything. Writing the tests also made me understand my own code better, because I had to decide what the right answer should be before running it.

**6. Using AI responsibly**

An AI assistant helped me write and check a lot of the code. The risk is submitting code I cannot explain. To manage this, I ran everything myself on the real data, compared every number in the report with the outputs, and practised explaining and changing the code (docs/defense_notes.md). In future projects I want to write the first version of each function myself and use AI more for review and testing.

**7. What I would do next**

I would ask SDCI for the review history of each permit (correction cycles, design review meetings, applicant response time), so I could find which step causes the delay. I would also try a model that predicts the waiting time of a new permit, tested on permits it has not seen.
