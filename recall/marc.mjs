import {plan} from './planner.mjs'

const fields = ['245','246','247']
const source = field => 'https://www.loc.gov/marc/bibliographic/bd'+field+'.html'
const normalize = s => s.trim().toLowerCase().replace(/\s+/g,' ')

function sectionRows(html, field, indicator) {
  if (!fields.includes(field) || ![1,2].includes(indicator)) return null
  if (!html.includes('<title>MARC 21 Format for Bibliographic Data: '+field+':')) return null
  const headings = [...html.matchAll(/<strong>(First|Second) Indicator - [^<]+<\/strong>/g)]
  if (headings.length!==2 || headings[0][1]!=='First' || headings[1][1]!=='Second') return null
  const end = html.indexOf('SUBFIELD CODES', headings[1].index)
  if (end<0) return null
  const section = html.slice(headings[indicator-1].index, indicator===1 ? headings[1].index : end)
  const rows = [...section.matchAll(/<span class="valueLabel">([#0-9-]+) - ([^<]+)<\/span>/g)]
  return rows
}

export function extract(html, field, indicator, label) {
  const rows=sectionRows(html,field,indicator)
  if (!rows || typeof label!=='string') return null
  const hits = rows.filter(x => normalize(x[2])===normalize(label))
  if (hits.length!==1) return null
  return {code:hits[0][1], label:hits[0][2]}
}

async function download(url) {
  const res=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(12000)})
  if (!res.ok || res.url!==url || !res.headers.get('content-type')?.includes('text/html'))
    throw new Error('Unexpected source')
  return res.text()
}

// Reuse pages only within this batch. Persist only accepted records in the host.
export async function lookup(requests, library=[], {online=false,load=download,ttlMs=86400000}={}) {
  if (!Number.isFinite(ttlMs) || ttlMs<0) throw new TypeError('ttlMs')
  const pages=new Map(), results=[], additions=[]
  const now=Date.now()
  for (const req of requests) {
    if (!Array.isArray(req)) { results.push({action:'clarify'}); continue }
    const [field,n,label]=req
    if (!fields.includes(field)||![1,2].includes(n)||typeof label!=='string'||!label.trim()){
      results.push({action:'clarify'}); continue
    }
    const url=source(field)
    const part={kind:'public',topic:'MARC Bibliographic',version:'LOC live',field:field+'/'+n+'/'+normalize(label)}
    const valid=library.filter(x=>x && x.source===url && Number.isFinite(x.checked) &&
      x.checked<=now && now-x.checked<ttlMs)
    const prior=plan(part,valid,{approvedQuery:url})
    if (prior.action==='use') { results.push({...prior,via:'library'}); continue }
    if (prior.reason==='conflict'||online!==true) {
      results.push({action:'unresolved',reason:prior.reason==='conflict'?'conflict':'offline'}); continue
    }
    if (!pages.has(url)) pages.set(url,Promise.resolve().then(()=>load(url)).catch(()=>null))
    const html=await pages.get(url)
    const hit=typeof html==='string' && extract(html,field,n,label)
    if (!hit) {
      results.push({action:'unresolved',reason:html?'no-unique-match':'source-unavailable'}); continue
    }
    const entry={...part,claim:hit.code,locator:field+' / indicator '+n+' / '+hit.label,
      source:url,checked:now,reviewed:true}
    additions.push(entry)
    results.push({...plan(part,[entry],{attempted:true}),via:'source'})
  }
  return {results,additions,requests:pages.size}
}

// Present labels only. The model never has to predict codes.
export async function labels(field, indicator, {online=false,load=download}={}) {
  if (online!==true || !fields.includes(field) || ![1,2].includes(indicator)) return []
  try {
    const rows=sectionRows(await load(source(field)),field,indicator)
    return rows ? rows.map(r=>r[2]) : []
  } catch { return [] }
}

// A short-lived, per-job source snapshot shared by label discovery and lookup.
export function sourceSession(load=download) {
  const pages=new Map()
  const shared=url=>{
    if (!pages.has(url)) pages.set(url,Promise.resolve().then(()=>load(url)))
    return pages.get(url)
  }
  return {
    labels:(field,n)=>labels(field,n,{online:true,load:shared}),
    lookup:(queries,library=[])=>lookup(queries,library,{online:true,load:shared}),
    get requests(){return pages.size}
  }
}
