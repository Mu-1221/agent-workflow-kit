# 哪些问题值得查，查到的资料能回答吗？

一份手册写着主标题代码，却没有副标题代码。它命中了标题这个主题，依然无法支持副标题的答案。先检查来源和字段，能少一次无效的长推理。

运行 `node recall/research-demo.mjs`。Atlas 是虚构的测试规范。第一条输出直接处理普通任务。第二条只为缺少的字段生成查询建议。示例用合成记录模拟宿主核实新资料，随后给出短提示和可追溯的出处。

## 在已有工作流中使用

1. 从现有任务书或同轮模型输出中取得 kind。direct 用于确定性工作，local 交本机核查，history 查项目决定，public 表示需要公共资料。direct 加 exact、unsure 或 changed 会要求澄清，避免把未决问题当作已解决。
2. 每个公共知识点单独调用 plan。topic、version、field 均须明确。宿主将已审核、在有效期内的资料作为第二个参数。只有同主题、同版本、同字段且 reviewed 为 true、未被 invalidated 标记、具有 claim、source、locator 的记录才可用。多个不同结论暂停采用，按去掉首尾空格后的文本比较。
3. 缺依据时默认返回 prepare-query。宿主仅在核对公开范围后单独提供 approvedQuery。research 是建议，无联网副作用。不要把私有任务、模型输出或未审核记录直接当作查询或批准。
4. 查证后更新记录，按当前证据清理已解决的 changed 标记，用 attempted:true 再判。仍缺资料时返回 unresolved，不自动循环。历史回忆中的资料只作参考，不能当成当前授权。

~~~js
import {plan} from './recall/planner.mjs'
const part = {kind:'public', topic:'atlas', version:'v2', field:'title.secondary'}
console.log(plan(part, [])) // prepare-query
console.log(plan(part, [], {attempted:true})) // unresolved
~~~

## 能力边界与验证

固定任务可由程序直接传入标签。自然语言拆题仍依赖宿主或模型。模块不核实原文真伪、自动识别隐私、判断同义句或选择搜索服务。未识别的类型、字段或版本需要补充，不能当成默认查询授权。

离线测试包含原有 13 项和新增 19 项。另用一次独立模型调用处理五条合成任务，标签与直接计算结果符合预期；本地回放只对缺少的副标题提出查询。补充对应记录后切换为 use。此项是小样本集成检查，不能推算节省比例。包中仅含合成数据和测试，不含模型日志。

研究背景见 [研究路径](RESEARCH.md)。对照现实例子，可查阅[美国国会图书馆 MARC 246](https://www.loc.gov/marc/bibliographic/bd246.html) 的两个指示符。只核对第一指示符，无法证明第二指示符的取值。
