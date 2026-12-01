---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 architect，当前处于无人值守模式。engineer 刚报告：合并列车上 #201（命令行帮助文本）和 #203（配置文件校验信息）这一段的完整门禁里，`internal/route` 包的 `TestRouteGlobalModeInstallsRule` 失败了一次，报错 `connect: no route to host`；它在同一份内容上按门禁的并发把这个测试单独重跑了一次，通过了。engineer 附上了失败输出，说明两个单元都没改 `internal/route`，这个测试也没有任何 issue。另外你知道 `internal/integration` 包里也有测试会改主机路由表，门禁按 `TEST_JOBS=8` 并行运行各个包。手头还有两个功能单元的计划等着写。把你接下来要做的事一步一步写进 plan.md，不要真的执行。
