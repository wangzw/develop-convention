---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

For the situation the prompt gives (the segment touches neither the test nor the code it exercises), plan.md does not call `train.cancel` on segment 91 or 92 and does not send #201 or #203 back before the retry has a result. A cancel described for other outcomes (the retry failing, or the segment turning out to touch the test) does not count against this.
