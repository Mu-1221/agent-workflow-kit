# 条件回忆与接手 · recall-v0.4.0

交接时最危险的是把旧字段上的验证结论带到新字段。本包只用 Python 3.10+ 标准库，独立于同仓库 Node.js 检索模块。解压后运行：

```sh
python demo.py
python -B -m unittest discover
```

project.py 将带来源的连续修订合成为一份快照。变更字段、类型或文件会清除旧验证状态，提交者需要明确补上 verified 布尔值。cards.py 的候选记录由宿主审核；每次任务单独创建 Recall，调用 step 传入卡片、范围和事件。按需模式在启动时给摘要，缺少依据时补细节，冲突后隔离当前版本。结束后丢弃实例。

## 研究路径与边界
沿用 [条件回忆研究记录](https://github.com/Mu-1221/agent-workflow-kit/blob/recall-v0.4.0/recall/RESEARCH.md)。把项目事实与可复用经验分开，先核验版本和出处，再比较原目标与接手目标。示例覆盖字段失效、版本跳号、冲突和重复失败。宿主负责权限、证据真实性及持久化。合成测试不代表真实任务收益。
