import {sample,replay} from './fixture.mjs'
for(const mode of ['full','hint','adaptive']){
  for(const events of [['start','progress'],['start','failed','repeated','progress']]){
    const rows=replay(sample,mode,events)
    console.log(mode,events.join('/'),rows.map(r=>r.action).join('/'),rows.reduce((n,r)=>n+r.text.length,0))
  }
}
