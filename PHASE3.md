# 三期工程进度 · 2026-12-26

|独立组件|当前预发布|验证入口|
|---|---|---|
|[分区任务看板](execution/board/)|[execution-v0.6.0](https://github.com/Mu-1221/agent-workflow-kit/releases/tag/execution-v0.6.0)|在组件目录运行 python -B -m unittest discover|
|[接手与条件回忆](recall/handoff/)|[recall-v0.4.0](https://github.com/Mu-1221/agent-workflow-kit/releases/tag/recall-v0.4.0)|python demo.py|
|[闲时策略与回执](idle/)|[idle-v0.1.0](https://github.com/Mu-1221/agent-workflow-kit/releases/tag/idle-v0.1.0)|在组件目录运行 python -B -m unittest discover|

每个组件都有独立 ZIP，包含说明、测试、许可与[宣言](MANIFESTO.md)。三者可分别采用，无需统一升级。旧执行器和检索模块保持原接口。
本地工程已连接启动摘要、工单接续、归档核查及异常分组。公开版只交付可脱离宿主复现的部分。真实跨宿主认领、长期闲时收益仍待验证。当前没有随包提供账号、后台服务、真实记忆或会话数据。
