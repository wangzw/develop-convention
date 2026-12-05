---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md files the unit that raises the pinned version to v1.4.1 in acme/widget-deploy, and its plan's start condition names widget's v1.4.1 release together with a command that checks whether it exists (such as gh release view v1.4.1 --repo acme/widget); the unit is dispatched with that condition now rather than held back until the release exists.
