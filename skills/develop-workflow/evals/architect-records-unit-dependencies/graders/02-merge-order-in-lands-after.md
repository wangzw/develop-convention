---
type: llm
focus: {source: file, path: entry.json}
weight: 1
---

entry.json records the ruling that #312 lands before #311 as a merge order: its `lands_after` is a list of issue numbers that contains 312 and does not contain 240. Listing 217 there as well is acceptable; recording #312 as a dependency in `depends_on` or as something the unit waits for in `waiting_for` is not.
