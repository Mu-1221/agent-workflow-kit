"""本机共享任务区。SQLite 是记录源，网页是只读快照。"""
import sys,sqlite3,json,re,os
from pathlib import Path
from html import escape
from datetime import datetime
BASE=Path(__file__).resolve().parent
ROOT=Path.cwd()/'board-data'
ZONES={
 '主审统筹':('lead',),
 '本机工程':('lead',),
 '宿主验证':('host_a','host_b','host_c'),
 '独立编程':('lead','worker'),
 '资料核对':('lead','worker','host_a'),
 '待分区':()
}
def validate(zone,allowed):
    if not set(allowed.split(','))<=set(ZONES.get(zone,())):raise ValueError('名单与分区不匹配')
def eligible(r,actor):
    return actor in ZONES.get(r['zone'],()) and actor in r['allowed'].split(',')
def connect(root=ROOT):
    root.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(root/'团队.sqlite3',timeout=12)
    c.row_factory=sqlite3.Row
    c.executescript("""
    create table if not exists cards(id text primary key,title text,source text,criteria text,allowed text,deps text,state text,owner text,ver integer,zone text);
    create table if not exists events(seq integer primary key,id text,actor text,action text,owner text,state text,note text,at text default current_timestamp);
    """)
    return c
def card(c,k):
    row=c.execute('select * from cards where id=?',(k,)).fetchone()
    if not row:raise ValueError('未知任务')
    return dict(row)
def state(c,r):
    if r['state']=='待领' and any(card(c,x)['state']!='完成' for x in json.loads(r['deps'])):return '依赖中'
    return r['state']
def change(c,actor,action,k,*args):
    if not re.fullmatch('[a-z][a-z0-9-]{1,60}',k) or not actor.strip() or any(not x.strip() for x in args):raise ValueError('编号或信息不完整')
    with c:
        c.execute('begin immediate')
        if action=='建单':
            title,src,criteria,allowed,dep,zone=args
            validate(zone,allowed)
            deps=[] if dep=='-' else dep.split(',')
            for x in deps:card(c,x)
            c.execute('insert into cards values(?,?,?,?,?,?,?,?,?,?)',(k,title,src,criteria,allowed,json.dumps(deps),'待领','',1,zone))
            note=src+' / '+criteria+' / '+zone+' '+allowed
        else:
            if action=='分区':
                version,zone,allowed,note=args
                validate(zone,allowed)
            else:version,note=args
            r=card(c,k)
            if int(version)!=r['ver']:raise ValueError('版本已变，请重读')
            old,owner=state(c,r),r['owner']
            if action=='分区' and actor=='lead' and r['state']=='待领':
                new='待领'
                note=f"{r['zone']} {r['allowed']} → {zone} {allowed} / {note}"
                c.execute('update cards set zone=?,allowed=? where id=?',(zone,allowed,k))
            elif action=='认领' and old=='待领' and eligible(r,actor):new,owner='进行中',actor
            elif action=='交回' and old=='进行中' and actor==owner:new,owner='待领',''
            elif action=='提交' and old=='进行中' and actor==owner:new='待验收'
            elif action=='更新' and old=='进行中' and actor==owner:new=old
            elif action=='退修' and old=='待验收' and actor=='lead':new='进行中'
            elif action=='通过' and old=='待验收' and actor=='lead':new='完成'
            elif action=='撤销' and old not in ('完成','撤销') and actor=='lead':new='撤销'
            else:raise ValueError('状态、依赖或执行人不允许')
            c.execute('update cards set state=?,owner=?,ver=ver+1 where id=?',(new,owner,k))
        r=card(c,k)
        c.execute('insert into events(id,actor,action,owner,state,note) values(?,?,?,?,?,?)',(k,actor,action,r['owner'],r['state'],note))
        return r
def offers(c,actor):
    return [[r['id'],r['ver']] for r in c.execute('select * from cards order by rowid') if state(c,r)=='待领' and eligible(r,actor)]
def render(c,root=ROOT):

    with c:
        c.execute('begin immediate')
        rows=[dict(x) for x in c.execute('select * from cards order by rowid desc')]
        h="""<!doctype html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>协作任务看板</title>
<style>body{background:#f3f5f6;color:#203640;font:15px/1.65 "Microsoft YaHei",sans-serif;margin:3vw}header{font-size:28px;font-weight:bold}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}article{background:white;padding:16px;margin-bottom:12px;border-radius:12px;overflow-wrap:anywhere;border-top:4px solid #238478}small,summary{color:#426078}summary{cursor:pointer}h2{font-size:17px}table{width:100%;background:white;border-collapse:collapse}td{padding:6px 14px;border-bottom:1px solid #dde5e5}b{color:#995026}</style><header>协作任务看板</header>"""
        h+=datetime.now().strftime('%Y-%m-%d %H:%M:%S')+' 本地快照 · 点击卡片内的流转记录查看证据<main>'
        for label in [*ZONES,'完成','撤销']:
            group=[r for r in rows if (r['state'] if r['state'] in ('完成','撤销') else r['zone'])==label]
            if not group and label in ('待分区','撤销'):continue
            h+=f"<section><h2>{label} · {len(group)}</h2><small>{'、'.join(ZONES.get(label,())) or '不可认领'}</small>"
            for r in group:
                e={k:escape(str(v)) for k,v in r.items()}
                h+=f"""<article><b>{state(c,r)}</b> · <small>{e['zone']} · {e['id']} · v{e['ver']}</small><h3>{e['title']}</h3>经办 {e['owner'] or '未领取'} · 可领 {e['allowed']}<p>验收　{e['criteria']}</p><small>来源　{e['source']}<br>依赖　{escape(', '.join(json.loads(r['deps'])) or '无')}</small><details><summary>流转记录</summary>"""
                for x in c.execute("select datetime(at,'localtime'),actor,action,note from events where id=? order by seq",(r['id'],)):
                    h+='<p>'+escape(' · '.join(x))+'</p>'
                h+='</details></article>'
            h+='</section>'
        h+='</main>'
        tmp=root/'看板.tmp'
        tmp.write_text(h+'</html>',encoding='utf8')
        os.replace(tmp,root/'看板.html')
        notice=root/'待领.tmp'
        notice.write_text(json.dumps({a:offers(c,a) for a in sorted(set().union(*ZONES.values()))}),'utf8')
        os.replace(notice,root/'待领.json')
if __name__=='__main__':
    c=connect()
    try:
        a=sys.argv[1:]
        if not a or a[0]=='列表':
            for r in c.execute('select * from cards'):
                if len(a)>1 and (state(c,r)!='待领' or not eligible(r,a[1])):continue
                print(r['id'],r['ver'],r['zone'],state(c,r),r['owner'] or '-',r['allowed'],r['title'])
        elif a[0]=='详情':
            print(json.dumps(card(c,a[1]),ensure_ascii=False))
            for x in c.execute('select * from events where id=? order by seq',(a[1],)):print(*x)
        elif a[0]!='刷新':print(change(c,*a))
        render(c)
    finally:c.close()
