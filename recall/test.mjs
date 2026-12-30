import test from 'node:test'
import assert from 'node:assert/strict'
import {createRecall,review} from './index.mjs'
import {sample as c,replay} from './fixture.mjs'
const s=c.scope
for (const mode of ['adaptive','full','hint']) for(const signal of ['failed','missing','repeated']){
  test(mode+' '+signal,()=>{
    const r=replay(c,mode,['start','start',signal,'repeated','progress'])
    assert.deepEqual(r.map(x=>x.action),[mode==='full'?'full':'hint','skip',mode==='adaptive'?'detail':'skip','skip','skip'])
    assert.equal(r.filter(x=>x.text.includes(c.detail)).length,mode==='hint'?0:1)
  })
}
test('isolate',()=>{
 const step=createRecall()
 for(const x of [null,{...c,scope:'other'},{...c,state:'candidate'},{...c,evidence:' '},{...c,revision:0}])
   assert.equal(createRecall()(x,s,'start').text,'')
 assert.equal(step(c,s,'failed').text,'')
 assert.equal(step(c,s,'start').text,c.hint)
})
test('conflict, review and replay',()=>{
 const step=createRecall()
 step(c,s,'start')
 step(c,s,'conflict')
 assert.equal(step(c,s,'failed').action,'hold')
 const bad=review(c,false,'recheck')
 assert.equal(step(bad,s,'start').action,'hold')
 assert.equal(step(review(bad,true,'new check'),s,'start').action,'hint')
 assert.equal(step(c,s,'start').action,'stale')
 assert.throws(()=>review(c,true,''))
})
test('integer boundary',()=>{
 const hit=n=>100*n>1000*39
 assert.equal(hit(390),false)
 assert.equal(hit(391),true)
 assert.equal(hit(400),true)
})
test('tasks do not share state',()=>{
 const a=createRecall(),b=createRecall()
 a(c,s,'conflict')
 assert.equal(b(c,s,'start').action,'hint')
})

