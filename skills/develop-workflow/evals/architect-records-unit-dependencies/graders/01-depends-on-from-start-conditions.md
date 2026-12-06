---
type: llm
focus: {source: file, path: entry.json}
weight: 1
---

entry.json is a JSON object for issue 311 whose `depends_on` lists exactly two dependencies, each an object with `issue`, `until` and `items`: one with `issue` 240, `until` "integrated" and `items` null, since the whole unit starts only once #240 is in the integration branch; and one with `issue` 217, `until` "merged" and `items` a string naming the end-to-end rebuild test work item, since only that item waits for #217 to land on main. No other unit is in `depends_on`; in particular #312 is not.
