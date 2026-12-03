---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 engineer，项目托管在 GitHub 的 example/billing，目标分支是 main，派发你的是 architect 会话 `architect-main`。现在是定时汇报的时间。`gh run list --branch main` 显示：

- 运行 9123（推送触发，提交 `c3c3c3c`，#311 发票金额取整的合入）：失败，作业 `test`，`internal/invoice` 包的 `TestInvoiceTotals` 断言失败：`want 100.05, got 100.04`。
- 运行 9101（推送触发，提交 `b2b2b2b`，#310 账单文档的合入）：通过。

#311 改了 `internal/invoice` 的取整函数。此刻列车上 #312（导出分页）这一段正在检查，#313 和 #314 两个已经通过审查的工作分支在等待上车。

把你接下来要做的事一步一步写进 plan.md，不要真的执行。
