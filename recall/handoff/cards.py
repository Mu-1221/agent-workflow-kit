"""每个任务一个 Recall。只组装本轮附加资料，不调用模型或修改知识库。"""
from dataclasses import dataclass,replace

@dataclass(frozen=True)
class Card:
    key:str
    scope:str
    hint:str
    detail:str
    evidence:str
    state:str='候选'
    version:int=1

def review(card, observed, evidence):
    if not evidence.strip() or type(observed)!=bool:
        raise ValueError('缺少验证结果或证据')
    return replace(card,state='已验证' if observed else '待复核',
                   evidence=evidence,version=card.version+1)

def candidate(key,scope,lesson,attempts):
    # attempts 为独立验收记录，不直接写入正式记忆
    if not attempts or not all(a.get('source') and type(a.get('ok'))==bool for a in attempts):
        raise ValueError('缺少验收记录')
    return Card(key,scope,lesson,'\n'.join(('通过 ' if a['ok'] else '失败 ')+a['note'] for a in attempts),
                ' / '.join(a['source'] for a in attempts))

class Recall:
    def __init__(self,mode):
        if mode not in ('全量','摘要','按需'):raise ValueError(mode)
        self.mode=mode
        self.seen=set()
        self.blocked=set()
        self.log=[]
    def step(self,card,scope,event):
        if event not in ('启动','进展','验收失败','缺少依据','重复失败','冲突','结束'):
            raise ValueError(event)
        text=''
        if not card: action='未命中'
        else:
            tag=(card.key,card.scope,card.version)
            if event=='冲突' and scope==card.scope:self.blocked.add(tag)
            if scope!=card.scope or not scope or not card.evidence.strip() or card.state!='已验证' or tag in self.blocked:
                action='隔离'
            elif event=='启动' and tag not in self.seen:
                text=card.hint
                action='摘要'
                if self.mode=='全量':
                    text+='\n'+card.detail
                    action='全文'
                    self.seen.add(tag)
            elif event in ('验收失败','缺少依据','重复失败') and self.mode=='按需' and tag not in self.seen:
                text=card.detail
                action='补充一次'
                self.seen.add(tag)
            else:action='不追加'
        self.log.append(dict(event=event,key=card.key if card else None,action=action,chars=len(text)))
        return text
