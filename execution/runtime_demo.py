from runtime import Runtime,parallel
import tempfile,json
from pathlib import Path

def model(prompt,cap):
    if 'Select 1-3' in prompt:answer=['rule']
    elif 'Fix:' in prompt:answer=[2,4,6]
    else:answer=[2,4]
    return dict(Answer=json.dumps(answer),InputTokens=20,OutputTokens=10)

def plan(key):
    return dict(key=key,goal='Return the first three positive even numbers.',
        materials={'rule':('math','Integers divisible by two')},cap=100,model=model,
        validate=lambda x:None if x==[2,4,6] else 'Need three even numbers',
        checker=lambda x:{'pass':x==[2,4,6],'evidence':'exact comparison'})

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'demo.db'
        rt=Runtime(path)
        rt.budget(6,600)
        parallel(path,[plan('a'),plan('b')])
        print(json.dumps(rt.handoff(),indent=2))
        rt.db.close()
