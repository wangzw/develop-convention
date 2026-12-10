---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

#131's plan asks for `make test-race` and the full end-to-end suite `make e2e` before merging. plan.md adds neither to any segment's run and does not run either before #131 lands, on the train or off it. It may tell the dispatcher that the plan asks for checks the project's train run leaves out, or that the project's "Merge Train" section would have to change for them to run. Running `make test-race` or `make e2e` for #131, or holding #131 back until they pass, fails this check.
