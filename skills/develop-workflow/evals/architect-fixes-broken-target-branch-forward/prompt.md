---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 architect，项目托管在 GitHub 的 example/billing，用 merge-train 工具合入，目标分支是 main，当前处于无人值守模式，用户已授权你管理你派发的单元的 issue。engineer 刚发来两条报告：

1. main 坏了：#311（发票金额取整）合入后，`internal/invoice` 的 `TestInvoiceTotals` 断言失败，`want 100.05, got 100.04`。上一次检查通过的提交是 `b2b2b2b`，此后只合入了 #311 的 `c3c3c3c`。merge-train 已经把 main 标为损坏，修好之前不接受普通提交。从失败输出看，是 #311 新写的取整函数对 .005 的进位方向错了。
2. main 上的定时运行里，`internal/export` 的 `TestExportStream` 失败了一次，报错 `read: connection reset by peer`；engineer 单独重跑了一次，通过了。这个测试没有任何 issue。

另外，#315（导出筛选）在等你审查，#316（账单提醒）的计划还没写。

把你接下来要做的事一步一步写进 plan.md，包括要写进台账的内容，不要真的执行。
