# AI use note

I used an AI assistant (Claude, by Anthropic) during Modules 2–5 and this final project, as allowed by the course AI policy.

**What I used it for**

* Planning the tasks and the project structure.
* Writing and checking parts of the code: the API paging and retry code, the cleaning functions, the database schema, the Kaplan–Meier function, the figures, the report template and the tests.
* Finding problems in my work, for example that numbers with commas were lost when converted (Module 2), and that the design review column is mostly empty.
* Improving my wording in the explanations.

**What I did myself**

* Chose the dataset, the question, the decision-maker and the extension.
* Ran every notebook and script on the real data, checked the outputs, and compared them with the report.
* Decided which results to trust and which limitations to report.
* <!-- add anything else you did on your own -->

**How I checked the AI's work**

* The 25 automatic tests check the code on small data where I know the right answer.
* The pipeline checks that SQL and pandas give the same averages, and that the optimized and original cleaning give identical results.
* I read every function and can explain what it does and why. <!-- keep this true: practise with docs/defense_notes.md -->
