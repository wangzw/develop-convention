---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 engineer。合并列车上有一段，包含两个已经验收通过的单元：#201（命令行帮助文本）和 #203（配置文件校验信息）。这一段的完整门禁刚跑完，只有一个失败：`internal/route` 包里的 `TestRouteGlobalModeInstallsRule`，报错是 `connect: no route to host`。两个单元都没有改 `internal/route` 包，也没有改这个测试测到的代码；这个测试目前没有任何 issue 记录过它失败。门禁按 `TEST_JOBS=8` 运行，main 自己的检查是通过的。把接下来要做的事一步一步写进 plan.md，包括可能出现的不同结果，不要真的执行。
