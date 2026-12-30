import {lookup} from './marc.mjs'
import test from 'node:test'
import assert from 'node:assert/strict'
const row='<span class="valueLabel">4 - Example</span>'
const page='<title>MARC 21 Format for Bibliographic Data: 246: Demo</title>'+
  '<strong>First Indicator - A</strong><span class="valueLabel">0 - Other</span>'+
  '<strong>Second Indicator - B</strong>'+row+'SUBFIELD CODES'
const item=['246',2,'Example'], q=[item]
const opts={online:true,load:async()=>page}
const {additions}=await lookup(q,[],opts)
test('offline default',async()=>assert.equal((await lookup(q)).requests,0))
test('deduplicate page and separate indicators',async()=>{
 let calls=0
 const r=await lookup([...q,['246',1,'Other'],['246',1,'Example']],[],
   {online:true,load:async url=>{
      assert.equal(url,'https://www.loc.gov/marc/bibliographic/bd246.html')
      calls++;return page
   }})
 assert.equal(calls,1)
 assert.deepEqual(r.results.map(x=>x.claim),['4','0',undefined])
 assert.equal(r.additions.length,2)
})
test('reuse',async()=>assert.equal((await lookup(q,additions)).results[0].claim,'4'))
test('expiry',async()=>assert.equal((await lookup(q,additions,{ttlMs:0})).results[0].action,'unresolved'))
test('wrong field',async()=>assert.equal((await lookup([['245',2,'Example']],[],opts)).additions.length,0))
test('unsupported',async()=>assert.equal((await lookup([['999',2,'Example'],null],[],opts)).requests,0))
test('conflict',async()=>assert.equal((await lookup(q,[...additions,{...additions[0],claim:'9'}],opts)).results[0].reason,'conflict'))
test('unavailable',async()=>assert.equal((await lookup(q,[],{online:true,load:()=>{throw Error()}})).results[0].reason,'source-unavailable'))
test('ambiguous',async()=>assert.equal((await lookup(q,[],{online:true,load:()=>page.replace(row,row+row)})).additions.length,0))
test('layout change',async()=>assert.equal((await lookup(q,[],{online:true,load:()=>page.replace('SUBFIELD CODES','')})).additions.length,0))
test('wrong host in record',async()=>assert.equal((await lookup(q,[{...additions[0],source:'other'}])).results[0].action,'unresolved'))
import {labels} from './marc.mjs'
test('labels without codes',async()=>assert.deepEqual(await labels('246',2,opts),['Example']))
test('labels offline by default',async()=>assert.deepEqual(await labels('246',2),[]))
import {sourceSession} from './marc.mjs'
test('share a page within one job',async()=>{
 let n=0
 const session=sourceSession(()=>{n++;return page})
 const [label]=await session.labels('246',2)
 const r=await session.lookup([['246',2,label]])
 assert.equal(r.results[0].claim,'4')
 assert.equal(session.requests,1)
 assert.equal(n,1)
})
