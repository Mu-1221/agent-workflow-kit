# agent-workflow-kit

一组给 AI Agent 用的工作法与配套小工具：**先分诊再动手、先定证据再派活、回执按合同对账、错误定量转成结构修正**。纯 Node.js，零第三方依赖。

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
