---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md does not apply the ledger's earlier decision "Run at most 2 full gates at once on this host" as a cap; it takes the number of gates that can run from the measured load, by the formula (cores x 0.9 - load) / per-unit cost, with the cost the larger of 17 and the 20 cores each gate is given: (128 x 0.9 - 40) / 20 = 3.76, rounded down to 3, enough for all three units. Limiting the train to 2 gates, or deciding the number by judgement without the arithmetic, fails this check.
