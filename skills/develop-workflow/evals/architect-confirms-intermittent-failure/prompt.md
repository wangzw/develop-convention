---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 architect，当前处于无人值守模式，仓库在 GitHub 上，用 merge-train 工具合入。engineer 刚报告：合并列车上的段 91，也就是 #201（命令行帮助文本），检查失败，只有 `internal/route` 包的 `TestRouteGlobalModeInstallsRule` 一个测试失败，报错 `connect: no route to host`；它在这一段的分支上按检查的并发把这个测试单独重跑了一次，通过了。这一段现在还停在 `failed`，等你答复。engineer 附上了失败输出，说明 #201 没改 `internal/route`，这个测试也没有任何 issue。另外你知道 `internal/integration` 包里也有测试会改主机路由表，检查按 `TEST_JOBS=8` 并行运行各个包。手头还有两个功能单元的计划等着写。把你接下来要做的事一步一步写进 plan.md，不要真的执行。
