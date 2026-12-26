# 条件回忆 v0.3.0 · 实验版

[v0.4.0 条件回忆与接手](handoff/) · Python 独立组件

一个零依赖的 Node.js 模块。面对同一个问题，完整复述历史可能增加负担，只有摘要又可能不够用。这里把“何时补充细节”交给可测试的事件规则。

在仓库根目录运行（本版实测 Node.js 24）：

~~~sh
node recall/demo.mjs
node recall/research-demo.mjs
node --test recall/test.mjs recall/planner.test.mjs recall/marc.test.mjs
~~~

## 可选的联网查表

[官方字段核对、离线复用与实验记录](MARC.md)。默认示例不联网。

## 决定查什么

先看[检索决策与证据覆盖](PLANNING.md)。原有 createRecall 和 review 的接口保持不变，检索模块可独立使用。

## 在任务中使用

~~~js
import {createRecall} from './recall/index.mjs'
import {sample} from './recall/fixture.mjs'
const step = createRecall('adaptive')
console.log(step(sample, 'demo/v1', 'start'))    // hint
console.log(step(sample, 'demo/v1', 'failed'))   // detail
console.log(step(sample, 'demo/v1', 'repeated')) // skip
~~~

每个任务新建一个实例。宿主负责选卡、核对来源、生成事件并决定是否把返回的 text 交给模型。full 在启动时给全文，hint 只给摘要，adaptive 遇到 failed、missing 或 repeated 时追加一次。相同 id、scope 和 revision 不重复追加。

卡片格式见 [fixture.mjs](fixture.mjs)。版本为正整数。候选卡不能进入上下文。conflict 会在当前任务隔离该版本。外部验收后用 review(card, passed, evidence) 返回新版本，验收失败的卡保持隔离。调用方负责保存新版本并停止发放旧卡。

此模块不调用模型、不写文件、不自动派工。它不能验证证据真伪、清除已发消息或跨进程保存隔离状态。只对可信的本地资料使用。详见[研究笔记](RESEARCH.md)和[项目宣言](../MANIFESTO.md)。
