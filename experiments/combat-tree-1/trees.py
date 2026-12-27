from bridge import *
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from statistics import mean,median
from functools import lru_cache
BUILD='v1'
OLD=PREV/'r2'
FIELDS='state m j word length fee draw turn auto quote total generate chance net back order trunc edges calls hits nodes exact sampled unique d1 d2 d3 quota failed cuts'.split()
def config(a,n=6,k=4):
    if a in ('G1','G'):return ['A',n,k,3,0,0]
    if a in ('T','E2'):return [a,n,k,3,2,0]
    if a[0] in 'AVX':return [a[0],n,k,3,int(a[1]),0]
    return [a[0],n,k,3,2 if a[0]=='F' else 3,int(a[1:])]
def root(h,r,a,count=0,flag=0,n=6,k=4,shift=0):
    return send(h,'frozen',r,*config(a,n,k),flag,shift,count)
def oldarm(a):return 'G' if a=='G1' else a
def policy(h,u,r,a,salt,n=6,k=4):
    st=stamp()
    obj=send(u,'battle',r,oldarm(a),12,24,salt) if a in ('G1','T','E2') else send(h,'forest',r,*config(a,n,k),0,salt,0)
    dt=duration(st,stamp())
    (paid,won,last),=obj['B']
    assert sum(d[5] for d in obj['D'])==paid
    return dict(paid=paid,won=won,last=last,steps=obj['D'],salt=salt,ns=obj['ns'],wall=dt['wall'],cpu=dt['cpu'])
def info(b,a):
    steps=b['steps']
    z=dict(paid=b['paid'],won=b['won'],steps=len(steps),ms=b['wall']/1e6,cpu=b['cpu']/1e6,rust=b['ns']/1e6,
           drink=sum(v in (82,84,85,86,87,92,94,95,96,97,118,119) for d in steps for v in d[3].to_bytes(d[4],'little')))
    if a in ('G1','E2','T'):
        c=Counter()
        for d in steps:c.update(unpack(d))
        q=dict(generate=c['gen'],net=c['neural'],edges=c['total'],trunc=c['alltrunc'],auto=c['auto'],
               calls=c['calls'],cuts=c['cuts'],failed=sum(bool(d[-1]) for d in steps))
    else:
        c=Counter()
        for d in steps:c.update(dict(zip(FIELDS,d,strict=True)))
        q={k:c[k] for k in FIELDS[11:]+['auto']}
    for key in 'generate chance net back order'.split():
        if key in q:q[key]/=1e6
    return dict(z,**q)
def pathof(f):return ' '.join(map(str,f[3].to_bytes(f[4],'little')))
def pool():return [r for r in get('pool.gz')['rows'] if not r['compact_alias'] and not r['public_alias']]
def pilot():
    v=pool()
    return get('old.gz')+[r for r in v if r['room']=='Normal'][:10]+[r for r in v if r['room']=='Weak'][:1]
def smoke():
    rows=[]
    with service(BUILD) as h, service(OLD) as u:
        for r in get('old.gz'):
            for name in ('G1','A1','A2','V2','F100','C80','E2'):
                q=root(h,r,name,flag=2 if name=='V2' else 0)
                d=dict(zip(FIELDS,q['D'][0],strict=True))
                if name in ['G1','E2']:
                    w=send(u,'menu',r,*r['state'],oldarm(name),12,24)
                    assert w['D'][0][:8]==q['D'][0][:8]
                    assert [f[1:4] for f in w['A']]==[f[2:5] for f in q['F']]
                    if d['auto'] and not d['failed']:
                        assert all(abs(f[-1]/(24 if name=='E2' else 1)-j[-1]/1e6)<.00001 for f,j in zip(w['A'],q['F']))
                if name=='A2':z=q
                if name in ['V2','F100']:assert q['F']==z['F'] and d['j']==z['D'][0][2]
                save(f"smoke/{r['rank']}-{name}.gz",q)
                rows.append(dict(rank=r['rank'],name=name,ix=d['j'],price=d['quote']/1e9,ms=d['total']/1e6,nodes=d['nodes'],exp=d['d2'],failure=d['failed']))
            print(r['rank'],[(v['name'],v['ix'],round(v['ms'],1),v['nodes']) for v in rows[-7:]])
    table('SMOKE.csv',rows)
def speed():
    out=[]
    arms=['G1','A1','A2','C55','C90','R90','E2','T']
    with service(BUILD) as h,service(OLD) as u:
        for i,r in enumerate(pilot()):
            salt=number('scout-tree',r['key'])
            p=i%len(arms)
            for a in arms[p:]+arms[:p]:
                b=policy(h,u,r,a,salt)
                save('pilot/'+r['rank']+'-'+a+'.gz',b)
                out.append(dict(rank=r['rank'],room=r['room'],a=a,**info(b,a)))
            print('pilot',i,[(r['a'],round(r['ms'],2),r['paid']) for r in out[-len(arms):]])
    table('PILOT.csv',out)
    for a in arms:
        rows=[r for r in out if r['a']==a and r['room']=='Normal']
        print(a,*[round(mean(r[k] for r in rows),4) for k in ['ms','cpu','paid','failed']])
if __name__=='__main__':
    for x in sys.argv[1:]:globals()[x]()
