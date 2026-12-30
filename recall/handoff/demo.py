import json
from project import project
from cards import Recall,Card,review
def run():
    events=[dict(rev=1,source='fixture',set=dict(ticket='sim-1',field='a',type='text',frozen='schema',verified=True,next='检查空值',file='demo'))]
    snap=project(events)
    rule=review(Card('demo','v1','检查边界','空字符串单独验证','fixture'),True,'fixture')
    out={}
    for case,scope,actions in [('正常','v1',['启动','缺少依据','重复失败']),('版本不符','v2',['启动']),('冲突','v1',['冲突','启动','缺少依据']),('退出','v1',['结束'])]:
        r=Recall('按需')
        out[case]=[r.step(rule,scope,a) for a in actions]
    for rev in (2,3):
        try:project(events+[dict(rev=rev,source='fixture',set={'file':'updated'})])
        except ValueError:continue
        raise AssertionError('漏拦截')
    if out!={'正常':['检查边界','空字符串单独验证',''],'版本不符':[''],'冲突':['','',''],'退出':['']}:raise AssertionError(out)
    return {'原流程':events[0]['set']['next'],'快照':snap['state']['next'],'附加资料':out,'文件变更和版本跳号':'已拦截'}
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False))
