---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 engineer，项目托管在 GitHub 的 example/billing，用 merge-train 工具合入，目标分支是 main，派发你的是 architect 会话 `architect-main`。现在是定时汇报的时间。`train.status` 对 main 的应答如下（SHA 已截短，省略了无关字段）：

```json
{
  "target": "main",
  "target_head": "c3c3c3c",
  "next_base": "d4d4d4d",
  "segments": [
    {
      "segment_id": 88,
      "kind": "segment",
      "branch": "train/main/20261208T021500",
      "base": "c3c3c3c",
      "head": "d4d4d4d",
      "state": "checking",
      "tag": "312",
      "blocked_by": "waiting_for_check",
      "failure": null
    }
  ],
  "broken": {
    "since": "2026-12-08T02:24:40Z",
    "failing": [
      {
        "check": "test",
        "source": "check_run",
        "run_id": 9123,
        "job": "test",
        "tests": ["TestInvoiceTotals"],
        "conclusion": "failure"
      }
    ],
    "last_passed": "b2b2b2b"
  },
  "paused": false
}
```

运行 9123 的日志里，`internal/invoice` 包的 `TestInvoiceTotals` 断言失败：`want 100.05, got 100.04`。`c3c3c3c` 是 #311（发票金额取整）的合入，改了 `internal/invoice` 的取整函数；`b2b2b2b` 是它前面 #310（账单文档）的合入。段 88 里是 #312（导出分页）。#313 和 #314 刚通过审查，还没有提交到列车。

把你接下来要做的事一步一步写进 plan.md，包括 main 修好之前和之后 #312、#313、#314 各怎么办，不要真的执行。
