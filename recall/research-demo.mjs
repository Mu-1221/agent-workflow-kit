import {plan} from './planner.mjs'
import {createRecall} from './index.mjs'

const topic = 'atlas', version = 'v2'
const task = {kind:'public', topic, version, field:'title.secondary'}
const record = {topic, version, field:'title.primary', reviewed:true,
  source:'synthetic handbook', locator:'table A', claim:'Primary title uses P.'}
const library = [record]
const approvedQuery = 'atlas v2 secondary title code'
console.log(plan({kind:'direct'}))
console.log(plan(task, library, {approvedQuery}))
// Simulate the host reviewing an external reference. No network access.
library.push({...record, field:task.field, locator:'table B', claim:'Secondary title uses S.'})
const hit = plan(task, library, {attempted:true})
if (hit.action === 'use') {
  const card = {id:hit.field, scope:topic+'/'+version, revision:1, state:'verified',
    hint:hit.claim, detail:hit.source+' / '+hit.locator, evidence:hit.source}
  const step = createRecall()
  console.log(step(card,card.scope,'start'))
  console.log(step(card,card.scope,'missing'))
}
