/** One instance per task. The caller owns evidence checks and access control. */
export function review(card, passed, evidence) {
  if (typeof passed !== 'boolean' || typeof evidence !== 'string' || !evidence.trim())
    throw new TypeError('Expected a verdict and evidence reference')
  return {...card, state:passed?'verified':'hold', evidence, revision:card.revision+1}
}

export function createRecall(mode='adaptive') {
  if (!['full','hint','adaptive'].includes(mode)) throw new TypeError('mode')
  const seen=new Set(), started=new Set(), latest=new Map(), blocked=new Set()
  return function step(card, scope, event) {
    const reply=(action,text='')=>({action,text})
    if (!card) return reply('miss')
    if (![scope,card.id,card.hint,card.detail,card.evidence].every(x=>typeof x==='string' && x.trim())
        || scope!==card.scope || !Number.isSafeInteger(card.revision) || card.revision<1)
      return reply('hold')
    const key=JSON.stringify([scope,card.id]), tag=JSON.stringify([key,card.revision])
    if (card.revision < (latest.get(key)??0)) return reply('stale')
    latest.set(key,card.revision)
    if (event==='conflict'||card.state!=='verified') blocked.add(tag)
    if (blocked.has(tag)) return reply('hold')
    if (event==='start' && !started.has(tag)) {
      started.add(tag)
      if (mode!=='full') return reply('hint',card.hint)
      seen.add(tag)
      return reply('full',card.hint+'\n'+card.detail)
    }
    if (mode==='adaptive' && started.has(tag) && !seen.has(tag)
        && ['failed','missing','repeated'].includes(event)) {
      seen.add(tag)
      return reply('detail',card.detail)
    }
    return reply('skip')
  }
}
