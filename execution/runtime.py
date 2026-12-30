"""Bounded engineering runs. Host owns materials, validators and approvals."""
import json
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
if __package__:
    from .queue_core import Queue,encode
else:
    from queue_core import Queue,encode

class Runtime(Queue):
    def __init__(self,path):
        super().__init__(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS limits(id INTEGER PRIMARY KEY,calls INT,output INT);
        CREATE TABLE IF NOT EXISTS attempts(job TEXT, n INT, cap INT, state TEXT,
          input INT, output INT, response TEXT, PRIMARY KEY(job,n));
        CREATE TABLE IF NOT EXISTS cues(job TEXT PRIMARY KEY, note TEXT);
        """)
    @classmethod
    def inspect(cls,connection):
        instance=cls.__new__(cls)
        instance.db=connection
        return instance.handoff()

    def budget(self,calls,output):
        if min(calls,output)<1:raise ValueError('invalid budget')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO limits VALUES(1,?,?)',(calls,output))
            if tuple(self.db.execute('SELECT calls,output FROM limits').fetchone())!=(calls,output):
                raise ValueError('budget already set')

    def reserve(self,key,n,cap):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            limit=self.db.execute('SELECT calls,output FROM limits').fetchone()
            count,total=self.db.execute('SELECT count(*),coalesce(sum(coalesce(output,cap)),0) FROM attempts').fetchone()
            if type(cap)!=int or cap<1 or not limit or count>=limit[0] or total+cap>limit[1]:
                raise ValueError('budget')
            job=self.get(key)
            if any(self.get(d)['state']!='accepted' for d in json.loads(job['deps'])):
                raise ValueError('dependency')
            self.move(key,{'ready' if n==1 else 'responded'},'calling',str(n))
            self.db.execute("INSERT INTO attempts(job,n,cap,state) VALUES(?,?,?,'pending')",(key,n,cap))

    def issue(self,key,reason):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.move(key,{'calling','responded','received','running'},'error',reason)
            self.db.execute('INSERT OR REPLACE INTO cues VALUES(?,?)',(key,reason))

    def ask(self,key,n,prompt,cap,model):
        self.reserve(key,n,cap)
        try:
            r=model(prompt,cap)
            a,i,o=r['Answer'],r['InputTokens'],r['OutputTokens']
            if not (isinstance(a,str) and 0<len(a.encode())<=65536 and
                    type(i)==type(o)==int and i>=0 and 0<=o<=cap):
                raise ValueError('receipt')
            with self.db:
                self.db.execute('BEGIN IMMEDIATE')
                self.move(key,{'calling'},'responded')
                self.db.execute("UPDATE attempts SET state='done',input=?,output=?,response=? WHERE job=? AND n=?",
                                (i,o,a,key,n))
        except Exception as e:
            self.issue(key,'unknown call: '+type(e).__name__)
            raise
        try:return json.loads(a)
        except ValueError:return None

    def run(self,key,goal,materials,model,validate,checker,deps=(),cap=800):
        # materials maps host-approved IDs to (short description, excerpt).
        contract=encode([goal,cap,sha256(encode(materials).encode()).hexdigest()])
        self.add(key,contract,deps)
        if self.get(key)['state']!='ready':return self.get(key)
        index={k:v[0] for k,v in materials.items()}
        ids=self.ask(key,1,goal+'\nSelect 1-3 relevant IDs. Return only a JSON array of IDs. No solution yet. '+encode(index),cap,model)
        if not (isinstance(ids,list) and 1<=len(ids)<=3 and all(isinstance(k,str) and k in index for k in ids)):
            self.issue(key,'invalid selection')
            return self.get(key)
        prompt=goal+'\nReturn solution JSON only. Reference data: '+encode({k:materials[k][1] for k in ids})
        for n in (2,3):
            try:answer=self.ask(key,n,prompt,cap,model)
            except ValueError as e:
                if str(e)=='budget':self.issue(key,'budget exhausted after selection')
                raise
            try:problem=validate(answer)
            except Exception as e:
                self.issue(key,'validator: '+type(e).__name__)
                raise
            if not problem:break
            prompt+='\nPrevious JSON: '+encode(answer)[:1600]+'\nFix: '+problem
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.move(key,{'responded'},'received',encode(ids))
        runner=checker
        if problem:
            def runner(_):return {'pass':False,'evidence':problem}
        job=self.verify(key,answer,runner,received=True)
        if job['state'] in ('failed','error'):
            with self.db:self.db.execute('INSERT OR REPLACE INTO cues VALUES(?,?)',(key,job['report']))
        return job

    def handoff(self):
        view=self.overview()
        links={j['id']:j['state'] for j in view['jobs']}
        for j in view['jobs']:
            blockers=[d for d in json.loads(j['deps']) if links[d]!='accepted']
            state=j['state']
            j['next']=('wait: '+','.join(blockers) if blockers else {
                'calling':'reconcile; never resend', 'responded':'check stored response',
                'received':'check stored response', 'running':'verify process state',
                'ready':'eligible', 'review':'owner review', 'failed':'revise under new ID',
                'error':'inspect evidence', 'paused':'await owner'
            }.get(state,'closed'))
        totals=self.db.execute('SELECT count(*),sum(input),sum(output),sum(coalesce(output,cap)) FROM attempts').fetchone()
        view['usage']=dict(zip(('calls','input','output','reserved_or_used'),[n or 0 for n in totals]))
        view['research']=[row[0] for row in self.db.execute(
            "SELECT job FROM attempts WHERE n=3 UNION SELECT job FROM cues ORDER BY job")]
        return view

    def overview(self):
        return {table:[dict(r) for r in self.db.execute('SELECT '+fields+' FROM '+table)]
                for table,fields in [('jobs','id,state,deps,note'),('attempts','job,n,cap,state,input,output'),('cues','*')]}

def parallel(path,plans):
    def worker(plan):
        rt=Runtime(path)
        try:return rt.run(**plan)
        finally:rt.db.close()
    with ThreadPoolExecutor(max_workers=2) as pool:return list(pool.map(worker,plans))

