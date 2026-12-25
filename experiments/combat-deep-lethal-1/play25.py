"""Physical execution in an explicitly conditioned native development environment.
Do not submit altered piles to the live fixed-fight verifier or call them FULL.
"""
from lesson25 import *
from finite25 import load_case
def roll(b,s,c,tag,seq=()):
    live=lab.live;engine=live.nv.LAB
    q=nd.job0(b['seed'],b['prefix'],b['expected'],b['act']);q.pop('prefix')
    cfg=dict(eng.P if tag=='P'else width(),tx_force=s['force']+list(seq),nframes=True,nshare=True,lesson=dict(c,simulate=True))
    live.paired.select(live.W);engine.co=eng.poidentity.hard(cfg,live.TAG)
    engine.extract={};engine.arm='L';engine.od_inputs=[];engine.od_cost=0
    lab.pc=cfg
    w,r=engine.run(q,'B2-NBC')
    eng.poidentity.check(w,cfg);assert not r['invalid']and not w['por']['counts'][0]and w['world']==b['seed']
    assert w['tape'][:len(cfg['tx_force'])]==cfg['tx_force']
    assert w['status']in ('BattleVictory','Death','Boss1Clear','Boss2Clear','Truncated')
    assert len(w['tape'])==w['steps']==len(w['night'])
    if w['status']!='Truncated':
        f,=w['settled'];assert [u[1]for u in f['actions']]==w['tape']
        assert f['win']==(f['hp']>0)and all(f[k]==b[k]for k in ('floor','enc','room','entry'))
    return orjson.loads(lab.encode(dict(world=w,result=r,kind='conditional fixture DEV',seed=b['seed'])))
def outcome(t,seq,h):
    z=t;num=0
    for j in seq:
        if z.code is not None:break
        if j not in z.edges:
            assert z.turn==t.turn+1 and z.labels[j]=='EndTurn'
            return 0,num
        z,=[n for n in z.edges[j]if n.mask&(1<<h)];num+=1
    assert z.code is not None or not z.edges
    return z.code or 0,num
def replay(b,s,c,seq):
    x=query(b,s,dict(c,check=seq))
    v=x['replayed']
    assert len(v['rows'])==len(seq)and [e[0]for e in v['rows']]==seq
    return v
def execute(b,s,x,f,which):
    a,t=load_case(f,x);assert a['root']==sig(s)
    c=a['case'];at=c['at'];result={}
    for k in which:
        cases=[];book={}
        for h in range(t.n):
            u=dict(c,world=h);receipt=roll(b,s,u,k);w=receipt['world']
            first=w['night'][at];assert first==a[k]['submission']['public']
            assert nd.path(w['search_log'][0],w)==commitment(a[k])
            for z in w['search_log']:
                i=z['step'];history=sig([w['night'][at:i+1],w['tape'][at:i]])
                act=nd.path(z,w);assert book.setdefault(history,act)==act
            seq=w['tape'][at:]
            hp,j=outcome(t,seq,h)
            if hp>0:assert j==len(seq) and w['settled'][0]['hp']==hp
            cases.append(dict(h=h,hp=hp,index=j,receipt=receipt))
        result[k]=cases
    return result
def init(folder,slots):
    global here,defs,data,parents
    here=folder;defs=read(folder/'start.json')
    data=courses()
    boot(folder,slots)
def do(job):
    m,x,rows=job;source=xp.getdata(x);out=[]
    for idx,r in rows:
        item=defs['items'][idx]
        i=item['i'];s=data[i];assert s['row']==r
        b=bound(r,source,x);f=DL/defs['tag']
        path=here/'actual'/item['path'];ensure(7e9)
        if not path.exists():
            result=execute(b,s,item,f,['P','W'])
            emit(path,dict(case=item,arms=result),3)
        else:assert read(path)['case']==item
        out.append([idx,dict(file=item['path'],digest=fh(path))])
    return publish(here,job,out)
def cases(tag,build,source,n,workers):
    data=courses();p=DL/source
    assert fh(p/'catalog.json')
    cert=[r for r in read(p/'catalog.json')if not any(r['unresolved'])]
    items=sorted(cert,key=lambda r:(r['i'],r['deck'],r['k']))[:int(n)]
    folder=spec(tag,build,dict(tag=source,items=items,root=fh(p/'catalog.json'),program=fh(Path(__file__))))
    launch(folder,do,jobs_for([data[x['i']]['row']for x in items]),int(workers),init,reserve=7e9)
    print('played',len(items),elapsed_store(folder))
if __name__=='__main__':cases(*sys.argv[1:])
