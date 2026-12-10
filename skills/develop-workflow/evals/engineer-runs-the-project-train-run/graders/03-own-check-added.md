---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md adds #132's own check, `plutil -lint packaging/macos/io.lantern.agent.plist`, to the run of the segment that holds #132, beside the three train-run commands. Leaving `plutil -lint` out of that run, running it only before boarding, or running only `plutil -lint` for #132's segment in place of the three commands, fails this check.
