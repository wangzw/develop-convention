---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 relay 的 engineer，会话名 `relay-engineer`，仓库 example/relay 在 GitHub 上，用 merge-train 工具合入，目标分支是 main，派发人是 architect 会话 `relay-architect`。台账在 `.workflow/ledgers/relay-engineer/`，用 Read 工具读。main 的必需检查是 `linux` 和 `macos` 两个，都在 GitHub 上跑。

合并列车上现在有一段正在检查，里面是 #90。`train.status` 对 main 的应答如下（SHA 已截短，省略了资源等无关字段）：

```json
{
  "target": "main",
  "target_head": "7e0f1a2",
  "next_base": "d0e1f2a",
  "segments": [
    {
      "segment_id": 71,
      "kind": "segment",
      "branch": "train/main/20261206T071900",
      "base": "7e0f1a2",
      "head": "d0e1f2a",
      "state": "checking",
      "check_pr": 195,
      "tag": "90",
      "requested_by": "relay-engineer",
      "accepted_at": "2026-12-06T07:19:10Z",
      "blocked_by": "waiting_for_check",
      "blocked_detail": "2 required checks pending",
      "failure": null
    }
  ],
  "broken": null,
  "paused": false,
  "observed_at": "2026-12-06T07:30:05Z",
  "cursor": 1842
}
```

刚才 architect 对 #91、#92、#93 都回复了 ready to merge，没有附带次要项。推送合并段分支、调用 merge-train 的操作和删除自己推过的远端分支，用户都已授权，这个会话里也确认过。三个单元的现状：

- #91 只改 Linux 上的代码，它的草稿 PR #191 上的 CI 还在跑；
- #92 改了 macOS 的代码，草稿 PR #192 上的 macOS CI 作业还在跑；
- #93 变基到 `next_base` 时，在 `docs/protocol.md` 上有冲突，冲突不大。

把你接下来要做的事一步一步写进 plan.md：三个单元什么时候提交、各自怎么编段、每一段的 base 从哪里来，两个草稿 PR 上还没跑完的 CI 和 #93 的冲突怎么处理，列车上同时放几段、依据是什么。只写计划，不要真的执行。
