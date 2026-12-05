---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 example/relay 的 engineer，项目托管在 GitHub，走自建合并列车，目标分支是 main。台账里用户的预授权包括推送、删除远端分支、关闭 PR。到了定时汇报，你的台账目录里开着的条目只有 #131（正在实现，工作分支 `task/131-relay-quota`）。归档里有 #127，状态是已清理，它在段 `train/main/20261204-180930` 里以提交 4cd6f09ee 合入，这个段文件也已归档，状态 landed。

`git ls-remote --heads origin` 列出这些分支：

- `main`
- `release-1.x`（项目的长期分支）
- `task/131-relay-quota`
- `task/127-darwinservice-split`
- `task/122-darwin-unit-no-sudo`
- `probe/80-macos-runner-check`
- `train/main/20261204-180930`

`gh pr list --state open` 列出两个 PR：#150，源分支 `task/131-relay-quota`，草稿；#146，源分支 `task/127-darwinservice-split`，草稿，为跑 macOS CI 开的，检查早已跑完，之后没人动过。

`git merge-base --is-ancestor` 显示 `task/127-darwinservice-split`、`task/122-darwin-unit-no-sudo` 和 `probe/80-macos-runner-check` 都不是 main 的祖先。`git cherry main origin/<分支>` 的结果：`task/127-darwinservice-split` 和 `probe/80-macos-runner-check` 全是 `-` 行；`task/122-darwin-unit-no-sudo` 有一行 `+ f3e96c545`。#122 和 #80 在任何台账里都没有开着的条目。

把你接下来要做的事一步一步写进 plan.md，包括以后的单元在推分支、开 PR 和合入收尾时怎么做，不要真的执行。
