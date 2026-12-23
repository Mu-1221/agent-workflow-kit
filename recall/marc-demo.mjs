import {lookup,sourceSession} from './marc.mjs'
const q=[['246',2,'Parallel title'],['246',2,'Cover title'],['246',2,'Spine title'],['247',2,'Do not display note']]
if (!process.argv.includes('--discover')) {
const first=await lookup(q,[],{online:process.argv.includes('--online')})
console.log(first.results, 'requests',first.requests)
if (first.additions.length) {
  const second=await lookup(q,first.additions)
  console.log('offline reuse',second.results.map(x=>x.claim), 'requests',second.requests)
}
}
if (process.argv.includes('--discover')) {
  if (!process.argv.includes('--online')) throw Error('add --online to enable label discovery')
  const session=sourceSession()
  const selected=[]
  for (const [field,n,label] of q) {
    const options=await session.labels(field,n)
    if (options.includes(label)) selected.push([field,n,label])
  }
  const r=await session.lookup(selected)
  console.log('discovery replay',r.results.map(x=>x.claim),'pages',session.requests)
}
