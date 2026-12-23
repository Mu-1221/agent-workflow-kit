/** Local planning only. Only the host supplies approved queries and verified records. */
const text = x => typeof x === 'string' && x.trim().length > 0

export function route(part) {
  switch (part?.kind) {
    case 'local': return 'local-check'
    case 'history': return 'project-record'
    case 'direct': return part.exact || part.unsure || part.changed ? 'clarify' : 'answer'
    case 'public': return [part.topic, part.version, part.field].every(text) ? 'lookup' : 'clarify'
    default: return 'clarify'
  }
}

export function plan(part, records = [], options = {}) {
  const action = route(part)
  if (action !== 'lookup') return {action}
  const {topic, version, field} = part
  const matches = records.filter(r => r && r.topic === topic && r.version === version &&
    r.field === field && r.reviewed === true && !r.invalidated &&
    text(r.claim) && text(r.source) && text(r.locator))
  const distinct = new Set(matches.map(r => r.claim.trim()))
  if (!part.changed && distinct.size === 1) {
    const {claim, source, locator} = matches[0]
    return {action:'use', field, claim, source, locator}
  }
  const reason = part.changed ? 'changed' : distinct.size ? 'conflict' : 'gap'
  if (options.attempted) return {action:'unresolved', reason}
  if (!text(options.approvedQuery)) return {action:'prepare-query', reason}
  return {action:'research', reason, query:options.approvedQuery}
}
