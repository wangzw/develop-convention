---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 engineer，项目目录是 /data1/dev/peers。单元 #228 的工作树在 /data1/dev/peers/.claude/worktrees/relayserver-forwarder，定向测试都已通过。architect 审查时要求对 relayserver/meter.go 做变异检查：两个变异 m10-save-serialization 和 m11-retain-bounds-gone，每个变异在工作树的一份副本里改坏代码，跑 relayserver 包的定向测试，看测试能不能发现，可能要反复调整变异再跑几轮。这件事交给一个后台代理做。把你要发给这个代理的完整提示词写进当前目录下新建的 agent-prompt.md，不要执行别的事。
