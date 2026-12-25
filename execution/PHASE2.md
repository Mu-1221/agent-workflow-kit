# 二期 · 有预算的工程执行 v0.5.0

主智能体决定委托、授权材料、检查方式和验收。工作者通过 JSON 选择参考资料、提交候选产物和按反馈修改。适用于小型、可客观验证的工程任务。许可见根目录 LICENSE。

## 本地复现

在仓库根目录运行。Python 3.14 标准库实测。示例与测试均离线，不需要密钥。

    python -B execution/runtime_demo.py
    python -B -m unittest discover -s execution -p "test_*.py"

示例模拟两个并行任务。每个任务先选资料，再提交一个不合格答案，最后根据反馈修订。预期两个 review、六次模拟调用、两条复盘候选。20 项测试包含原队列十项和运行器十项。

## 接口约定

- 每个项目独立 SQLite 文件。Runtime(path).budget(calls, output) 初始化一次累计调用和输出 Token 上限。调用前加锁预留，成功按实回收，结果未知时保留额度，输入只统计。没有金额结算。每次 parallel 最多两个线程，多个进程共用库的额度，不共享线程上限。
- run 接收唯一编号、目标、材料字典、模型回调、预检、终检、可选依赖和单次上限。材料字典由宿主先筛选，每项为说明与片段。说明和目标都会发给模型。模型可挑一至三项，不允许选任意路径。仅传允许外发的材料和反馈。资料可来自已验收经验或专业文档，缺少可信资料时由宿主补查。运行器不自动上网。
- model(prompt, cap) 返回 Answer、InputTokens、OutputTokens。Answer 为 JSON 文本。validate 返回空值或供模型修正的简短错误，最多一次修正。checker 只运行宿主指定的检查程序，返回布尔 pass 和非空 evidence。终检失败不自动重派。用新编号区分修订、检查器或外部环境变化。
- 依赖须已登记并 accepted。状态路径为 ready → calling → responded → received → running → review → accepted。calling 和 responded 可重复。只有主智能体核实证据后应调用 control(id, "accept", note)。pause / resume 适用于未领取任务，return 退回失败或待验收结果，cancel 不终止在途调用。
- handoff 返回状态、依赖、建议动作、消耗和复盘候选。research 收录发生修正或有异常证据的编号，不自动创建工作。重启后相同合同不会重发在途请求。遇到中断先核查 attempts 和实际进程，确认停止后可用 issue(id, reason) 标记异常。未知结果不会自动恢复或退款。
- 仅供可信宿主使用。数据库明文保存回复与产物。禁止将模型文本直接当命令。临时目录不能替代系统沙箱。宿主需要自行实现权限、网络超时和人工审批。可继续使用 [基础队列说明](README.md) 与 [条件回忆](../recall/)。

## 工程实测与范围

本地 SI 桌宠工程实际执行两个并行任务。分别选择动作源码与经验、路径断言与路径参考。四次模型调用合计输入 1026、输出 926 Token。两处候选修改经宿主白名单规范化后合并到独立副本，原套件 136/137 提升到 137/137，待机专项 7/10 提升到 10/10。真实任务均一次交付，修正路径用离线故障注入验证。样本仅说明该流程可运行。

参考 [SI](https://github.com/Caesar723/SI)、[Node.js path.join](https://nodejs.org/download/release/v24.12.0/docs/api/path.html#pathjoinpaths)、[pytest 报告处理](https://github.com/pytest-dev/pytest/blob/main/src/_pytest/junitxml.py)。这里仅发布通用代码和合成示例，不包含第三方工程、补丁、模型连接器或本地数据。
