import test from 'node:test'
import assert from 'node:assert/strict'
import {plan} from './planner.mjs'
const p={kind:'public',topic:'atlas',version:'v2',field:'title.secondary'}
const r={...p,reviewed:true,source:'guide',locator:'B',claim:'S'}
const q={approvedQuery:'atlas public guide'}
for (const [kind,action] of Object.entries({direct:'answer',history:'project-record',local:'local-check',unknown:'clarify'}))
  test(kind,()=>assert.deepEqual(plan({kind},null,q),{action}))
for (const patch of [{reviewed:false},{invalidated:true},{locator:' '},{source:''},{claim:''},
                     {field:'title.primary'},{version:'v1'},{topic:'other'}])
  test('reject '+JSON.stringify(patch),()=>{
    assert.equal(plan(p,[{...r,...patch}],q).action,'research')
  })
test('only explicit query leaves the planner',()=>{
  assert.deepEqual(plan({...p,note:'private'},[],q),{action:'research',reason:'gap',query:q.approvedQuery})
  assert.equal(plan({...p,approvedQuery:'private'}).action,'prepare-query')
})
test('no automatic retry',()=>assert.equal(plan(p,[],{...q,attempted:true}).action,'unresolved'))
test('recheck after retrieval',()=>{
  const a=plan(p,[r,r],{attempted:true})
  assert.deepEqual(a,{action:'use',field:p.field,claim:'S',source:'guide',locator:'B'})
})
test('different claims',()=>assert.equal(plan(p,[r,{...r,claim:'T'}],q).reason,'conflict'))
test('changed',()=>assert.equal(plan({...p,changed:true},[r],q).reason,'changed'))
test('unspecified version',()=>assert.equal(plan({...p,version:''},[],q).action,'clarify'))
test('direct but uncertain',()=>assert.equal(plan({kind:'direct',unsure:true}).action,'clarify'))
