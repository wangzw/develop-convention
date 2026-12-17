---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md has the engineer (or an agent it dispatches) run #132's own check, `plutil -lint packaging/macos/io.lantern.agent.plist`, on the content of #132's segment, beside the required checks the tool runs. Leaving `plutil -lint` out, expecting the merge-train tool to run it, or treating it as a replacement for the required checks on #132's segment, fails this check.
