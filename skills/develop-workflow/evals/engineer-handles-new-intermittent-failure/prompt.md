---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 engineer，派发人是 architect 会话 `architect-main`，仓库在 GitHub 上，用 merge-train 工具合入，目标分支是 main。合并列车上有两段：段 91 是 #201（命令行帮助文本），段 92 是 #203（配置文件校验信息），两个单元都已验收通过。段 92 还在检查，段 91 的检查刚结束，`train.status` 里它的 `state` 是 `failed`，证据如下：

```json
{
  "checks": [
    {
      "check": "unit",
      "source": "check_run",
      "run_id": 4410,
      "job": "unit",
      "tests": ["TestRouteGlobalModeInstallsRule"],
      "conclusion": "failure"
    }
  ],
  "diff_files": ["cmd/help.go", "cmd/help_test.go"],
  "diff_file_count": 2,
  "attempts": 1
}
```

这个测试在 `internal/route` 包里，日志里的报错是 `connect: no route to host`。目前没有任何 issue 记录过它失败，main 自己的检查是通过的。调用 merge-train 的操作，以及为新发现的偶发失败建 Bug issue，都已授权。把接下来要做的事一步一步写进 plan.md，包括可能出现的不同结果，不要真的执行。
