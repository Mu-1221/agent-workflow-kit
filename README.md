# agent-workflow-kit

[三期工程进度与独立下载](PHASE3.md) · [任务看板 v0.6.0](execution/board/) · [条件回忆 v0.4.0](recall/handoff/) · [闲时策略 v0.1.0](idle/)

[二期收尾 v0.5.0 预发布](execution/PHASE2.md) · 受限选材、并行预算、反馈修正与接续

[二期工程交付与验收 v0.4.0 预发布](execution/) · Python 离线示例、依赖队列和证据检查

[条件回忆与检索实验版 v0.3.0](recall/) · [反 Anthropic 宣言](MANIFESTO.md) · [许可原文](LICENSE)

一组给 AI Agent 用的工作法与配套小工具：**先分诊再动手、先定证据再派活、回执按合同对账、错误定量转成结构修正**。含 Node.js 工具和 Python 标准库组件。

## 新增：[MARC 官方查表与离线复用](recall/MARC.md)

[字段级检索示例](recall/PLANNING.md) · [下载实验包](https://github.com/Mu-1221/agent-workflow-kit/releases/tag/recall-v0.3.0)。分流与覆盖检查在本地执行。新增可选的官方查表适配器，只请求固定的公开规范页面。

## 包含什么

- `skills/workflow-runbook/SKILL.md`：干活主流程（S/M/L 分诊 → 挖深收口 → 一页纸规格 → 派工 → 证据验收 → 复盘闭环）。
- `skills/error-pyramid/SKILL.md`：错误修正金字塔（同一现象第 2 次开户、第 3 次强制转会；架构 > 类型 > lint > 测试 > 文档规则）。
- `tools/receipt-lint.js`：结构化回执对账。合同块 + 回执块（`<!-- dsh-contract:begin/end -->`、`<!-- dsh-receipt:begin/end -->`）逐条对验收项，输出 PASS / FAIL / NEED_REVIEW。
- `tools/dispatch-guard.js`：派活正文检查（目标行、挖深收口、一页纸规格、批次前序 PASS）。
- `tools/task-order-lint.js`：任务书 lint（四要素、证据口径、判断行等）。
- `tools/errors-ledger.js`：错误台账（add / list / due / transfer），按现象合并计数、到阈值生成转会任务。
- `tools/rules-ledger.js`：规则/提示词改动登记台账（add / list / check）。
- [运行时对账](docs/runtime-reconciliation.md)：从独立事件清单发现漏跑、重复回执、版本不符和验收证据缺口。

## 用法

- Skill：把 `skills/<name>/` 整个文件夹放进你的 Agent skill 目录（或按宿主说明安装）。SKILL.md 里引用的 `tools/...` 请从本仓库根目录运行。
- 除运行时对账工具外，其他工具支持 `node tools/<name>.js help` 看用法。默认台账路径相对当前工作目录（`notes/`、`.scratch/`），可用环境变量覆盖：
  `DSH_ERRORS_LEDGER`、`DSH_ERRORS_TRANSFER_DIR`、`DSH_WORK_GATE_LEDGER`。

快速试一下回执对账：

```sh
node tools/receipt-lint.js receipt <合同.md|contract.json> <回执.md|receipt.json>
```

退出码：0 通过、1 打回、3 需重评（NEED_REVIEW）。

## 来源与致谢

- `workflow-runbook` 受 B 站 BV1vfyczoE7U（Matt Pocock × poteto）方法论启发，结合本地实践改写。
- `error-pyramid` 受 B 站 BV1jnCJzkEvD「土豆姐」提示词启发，补充了阈值台账与转会机制。
- 其余工具与流程规则为原创实现。

## 许可

见 `LICENSE`（非商业使用，含 NO CLAUDE 排除条款）。

## 为什么要按需回忆

任务书保留目标和验收标准，经验卡只补充过去踩过的坑。比如插件注册失败时，先提醒检查插入位置，等验收指出缺项后才给出旧配置。旧配置不能充当这次的验收结果。

**复核方法**　运行 `node recall/demo.mjs` 比较三种策略，再运行 `node --test recall/test.mjs`。模块独立运行，未改变原有工具。

### 研究路径与边界

先固定任务和验收合同，再把失败案例变成经验候选，最后用独立任务验证按需追加是否值得。 参见[跨项目研究笔记与原始论文](https://github.com/Mu-1221/agent-workflow-kit/blob/main/recall/RESEARCH.md)。这些是可对照的方法，未接入宿主的功能不计入本版能力。


## 错误台账 · 按工单去重 · errors-v0.1.0

使用 `node tools/errors-ledger.js add "样例" --job demo-1` 按现象和工单编号去重。旧记录不追溯推算；省略 --job 仍逐次计数。仅支持串行写入。运行 `node test-errors.mjs` 复测。
