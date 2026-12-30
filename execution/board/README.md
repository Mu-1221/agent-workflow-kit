# 分区任务看板 · execution-v0.6.0

同一个任务在多个窗口里同时出现时，先确认谁可以接，再检查是否有人已经接走。此独立包仅需 Python 3.10+ 标准库。解压后在同一工作目录运行，示例要求空白数据目录。

```sh
python team.py lead 建单 demo-1 核对字段 合成样例 列出差异 worker - 资料核对
python team.py 列表 worker
python team.py worker 认领 demo-1 1 开始核对
python team.py worker 提交 demo-1 2 样例字段一致
python team.py lead 通过 demo-1 3 已独立复算
python team.py 详情 demo-1
python -B -m unittest discover
```

查看 board-data/看板.html。团队.sqlite3 保存事件，待领.json 仅输出合资格的编号及版本。所有参与者须使用同一个本地工作目录。失败后先读详情再尝试，不重复执行已提交的写入。
建单依次提供编号、标题、来源、验收条件、允许身份、前置编号和分区。多人或多前置用英文逗号，无前置填 -。变更需提供当前版本和说明。经办可更新、交回、提交；lead 可退修、通过、撤销，或对待领任务执行 分区 编号 版本 新分区 名单 理由。可选角色见 team.py 的 ZONES。

## 研究路径与边界
参考 [Claude Code Agent Teams](https://code.claude.com/docs/en/agent-teams) 的共享列表和任务认领。先用事务串行化写入，再用版本拒绝过期操作，最后检查资格与依赖。测试覆盖 12 路竞争、退修交接、越权、依赖与 HTML 转义。角色由调用方声明，只适合互信环境；不提供账号认证、跨机锁或防篡改保证。不要提交生成的数据目录。
