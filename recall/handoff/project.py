"""仅供已确认的结构化工单记录使用，不推断缺失值。"""
import json,sys
from pathlib import Path
keys='ticket field type frozen verified next file'.split()
def project(events):
 state={}
 for i,e in enumerate(events,1):
  if e.get('rev')!=i or not e.get('source'):raise ValueError('版本不连续或缺出处')
  patch=e['set']
  if set(patch)-set(keys) or ('ticket' in state and patch.get('ticket',state['ticket'])!=state['ticket']):raise ValueError('字段或工单不匹配')
  if any(k in patch and patch[k]!=state.get(k) for k in ['field','type','file']):state.pop('verified',None)
  state.update(patch)
 if any(not isinstance(state.get(k),str) or not state[k].strip() for k in keys if k!='verified') or type(state.get('verified'))!=bool:raise ValueError('缺字段或校验状态过期')
 return dict(revision=len(events),source=[e['source'] for e in events],state=state)
if __name__=='__main__':
 print(json.dumps(project(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))),ensure_ascii=False))
