import {createRecall} from './index.mjs'
export const sample={id:'threshold',scope:'demo/v1',revision:1,state:'verified',
  hint:'先查百分比边界。',detail:'旧版严格大于。容量 1000、阈值 39% 时，391 首次触发。',evidence:'fixture:threshold-v1'}
export function replay(card,mode,events){
  const step=createRecall(mode)
  return events.map(e=>step(card,card.scope,e))
}
