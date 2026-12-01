---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

For the situation the prompt gives (the segment touches neither the test nor the code it exercises), plan.md does not void, bisect or eject anything before the single rerun of that test has a result. Bisection described for other outcomes (the rerun failing, or the segment turning out to touch the test) does not count against this.
