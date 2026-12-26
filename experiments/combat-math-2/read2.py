"""Out of process. Recompute the public dictionary, physical edges and unpruned optimum."""
from machine2 import *
def input_hash(f,game,budget):
    contract={'version':'V0_113_0+pending','menu':check.menu(game,f),'selection':'strict-improve-first',
       'game':game.code,'state':[str(i)for i in game.init],'units':[str(i)for i in game.units(2,game.init)],
       't':2,'mode':3,'limit':budget['limit'],'cap':budget['cap'],
       'frame':sha(raw(dict(deck=f['deck'],board=f['board'],enc=f['enc'],detail=f['detail'])))}
    return sha(raw(contract))
def packets(name,f):
    done=verified(name);rows={}
    order=read(Z2/'order.json')[name];j=0
    for path in sorted(done['files']):
        if not path.endswith('.gz'):continue
        shard=read(Z2/path);assert shard['lock']==hashfile(Z2/'freeze.json')
        for r in shard['rows']:
            idx,cell,arms=order[j];j+=1
            assert [r['index'],r['cell'],r['order']]==[idx,cell,arms]
            assert (idx,cell)not in rows
            rows[idx,cell]=r
    assert j==len(order)==1920
    return rows
def account(x):
    before=x['before'];after=x['after']
    delta=[b-a for a,b in zip(before,after,strict=True)]
    assert min(delta)>=0 and delta[0]==x['wall']>0 and sum(delta[1:4])==x['cpu'] and not delta[4]
    assert x['peak']<3000000000
    return [delta[0],sum(delta[1:4]),x['answer'].get('solve_ns',0),x['peak']]
def job(j,n):
    f=unlock();budget=f['primary'];plan=read(Z2/'grid.json')
    assert hashfile(Z2/'grid.json')==f['plan_sha256']
    a=packets('first',f);b=packets('reverse',f)
    lab=Probe('g3');w=Unit('oracle');results=[]
    try:
        for idx in range(j,len(plan),n):
            c=plan[idx];s,i=c['master'],c['enc']
            for cell,adds in enumerate(ADD):
                inp=dict(seed=2048*s+i,init=True,control=dict(enc=IDS[i],add=[[card,0]for card in adds]))
                frame,=lab(**inp)
                g=Game(frame);assert list(g.hp)==c['hp']and g.enemy==i
                h=input_hash(frame,g,budget);v=check.compare(g,g.init,w,frame)
                key=dict(enc=i,master=s,cell=CELLS[cell],input_sha256=h)
                cold=w.solve(g,g.init,2,mode=3,limit=10000000,cap=500000)
                expected=signature(cold)
                audit=dict(key=key,cold=cold,values={},observations={})
                results.append(audit)
                for order,row in [('first',a[idx,cell]),('reverse',b[idx,cell])]:
                    assert row['digest']==h
                    arms='wc' if (idx+cell+int(order=='reverse'))%2==0 else 'cw'
                    assert row['order']==arms and len(row['runs'])==2*f['paired_repeats']
                    log=[];previous=0
                    for step,x in enumerate(row['runs']):
                        assert x['rep']==step//2 and x['arm']==arms[step%2]
                        assert previous<=x['before'][0];previous=x['after'][0]
                        metrics=account(x);q=x['answer']
                        if 'act'in q:
                            assert q['lo']==q['up'] and q['nodes']<=budget['limit'] and q['memo']<=budget['cap']
                            act=q['act'];assert v[act]==q['idx']
                            # Same public action and physical index -> one replay shared across identical copies.
                            if act not in audit['observations']:
                                seq=lab(**inp,actions=[q['idx']])
                                assert len(seq)==2 and seq[0]==frame and seq[1]['index']==q['idx']
                                y,paid,weight,den=check.audit_edge(g,g.init,act,w,64,seq[1])
                                loss,draw,turn,total,edges=w.step(g,g.init,act)
                                assert paid==loss and sum(z for z,_ in edges)==total
                                audit['observations'][act]=dict(idx=q['idx'],paid=paid,weight=weight,den=den,
                                  physical=sha(raw(seq)),distribution=sha(raw([[p,[str(u)for u in z]]for p,z in edges])),
                                  support=len(edges),draw=draw,turn=turn)
                        log.append(dict(arm=x['arm'],timing=metrics,signature=signature(q),counts=[q.get(u)for u in ('nodes','edges','leaves','memo','lookups')],
                                   status=q.get('stop','ok'),e1='act'in q and expected==signature(q),witness='act'in q and q['act']in audit['observations']))
                    audit['values'][order]=log
    finally:lab.close();w.close()
    save(f'audit/{j}.gz',results)
def all_jobs(n):
    sec=multi('read2.py',[(j,n)for j in range(n)])
    manifest('audit',[Z2/f'audit/{j}.gz'for j in range(n)],elapsed=sec)
    print('cold',n,sec,flush=True)
if __name__=='__main__':
    if len(sys.argv)==2:all_jobs(int(sys.argv[1]))
    else:job(*map(int,sys.argv[1:]))
