# 闲时策略 · idle-v0.1.0

独立 Python 3.10+ 模块。解压后运行以下离线样例，无需密钥。

```sh
python -c "from policy import decide,audit; print(decide(1200,False,False,0,None)); print(audit([('demo',2,'pending')]))"
python -B -m unittest discover
```

decide 的输入依次是空闲秒数、忙碌、暂停、当日已预留次数、距上次预留秒数（首次为 None）。示例策略要求空闲至少20分钟、间隔至少4小时、每天最多2次。run 仅表示条件满足。宿主仍须原子预留、检查授权与预算、执行前复查前台状态。
audit 输入为工单号、正整数轮次、pending 或 done 组成的三元组流。返回重复、缺号和未知回执。choose 读取按新到旧排列的主题、动作和正文，只保留最新动作仍为起意或续想的两个主题，每条最多360字符。传入前须按来源和可见范围过滤。

## 研究路径与边界
从 [执行预算与接续](https://github.com/Mu-1221/agent-workflow-kit/blob/execution-v0.5.0/execution/PHASE2.md) 延伸，先测试临界秒数与非法类型，再用固定种子的2000组乱序回执与简单实现比对。模块本身不读键鼠、不联网、不执行计划任务，也不自动重试。
