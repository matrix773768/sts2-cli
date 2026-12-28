"""One commitment only. The remaining policy is always E58. New chances after a frozen public state."""
from study import *
ARMS=['static','E24','E116']
def plan():
    z=lock()
    obs=get('readout/points.gz')
    views={i:get(f'contrast/{i}.gz')['quotes']for i in range(128)}
    tasks=[];changes=Counter();env=set()
    for w in obs:
        ix,h,i=w['ix'],w['h'],w['i']
        q=read('panel',ix)[1][h];v=views[i][w['s']]
        base=[q['path'],q['l']]
        alt={'static':q['a'][w['static']][19:21]}
        for b in (24,116):
            m=v[str(b)]
            assert m['s']==q['s'];alt['E'+str(b)]=[m['path'],m['l']]
        actions={a:path for a,path in alt.items()if base!=path}
        if actions:
            changes.update(actions.keys())
            keys=[number('regret1','one-observation',ix,h,u)for u in range(4)]
            env.update(keys)
            tasks.append(dict(ix=ix,h=h,i=i,turn=w['turn'],sig=w['s'],ref=base,alts=actions,keys=keys))
    assert changes==dict(static=661,E24=193,E116=148)
    assert len(env)==4*len(tasks)and not env.intersection(t[2]for t in get('start.json')['grid']+hist('lock.json')['grid'])
    msg=dict(time=now(),primary=digest(OUT/'lock.json'),code=digest(HOME/'deviate.py'),source=digest(OUT/'readout/points.gz'),
         interpretation='Exploratory after full-play results. First differing commitment only in each bout, then E58. Secondary first difference from turn 2 onward. Full collection of deviations for descriptive costs. No pathwise summation as policy gain.',
         stats='4 independent draws at each changed decision on a baseline prefix. Same fresh environment between alternatives per draw. Zero if never differs. Paired across masters.',
         tasks=tasks)
    print(save('ones/plan.json',msg),len(tasks),sum(len({tuple(i)for i in t['alts'].values()})+1 for t in tasks)*4)
def records():
    z=get('ones/plan.json');lock()
    assert z['primary']==digest(OUT/'lock.json')and z['code']==digest(HOME/'deviate.py')
    return z['tasks']
def forced(p,tr,r,s,key,seq):
    u=old.play(p,r,key,0,58,0,s,seq)
    assert old.check(u)and u['X'][0][:2]==seq and len(u.get('T',[]))<95
    a=u['X'][0];moves=[seq]+old.tape(u)
    trace=old.ask(tr,dict(r,state=s),'trace',[key,*sum(moves,[])])
    ts=u.get('T',[])
    assert trace['C']==[a[2:4]]+[[t[3],t[22]]for t in ts]and trace['B']==[u['B'][0][1:3]]
    assert trace['S'][0]==s and [code(y)for y in trace['S'][1:]]==[t[25]for t in ts]
    if ts:assert a[4]==ts[0][25]
    else:assert a[4]==u['B'][0][2]
    assert [t[17]for t in ts]==[t[25]for t in ts[1:]]+([u['B'][0][2]]if ts else [])
    return u
def run(a,b,n):
    tasks=records();pop=rows('panel');at=elapsed()
    def worker(w,items):
        with old.serve('v1',MODELS)as p,old.serve('v35p')as tr:
            for j in items:
                item=tasks[j];f=OUT/f'ones/data/{j}.gz'
                if f.exists():continue
                r=pop[item['i']];v,q=read('panel',item['ix']);s=q[item['h']]['s']
                assert sha(raw([r['entry'],s]))==item['sig']
                menu=[item['ref']]
                for path in item['alts'].values():
                    if path not in menu:menu.append(path)
                groups=[[forced(p,tr,r,s,k,seq)for seq in menu]for k in item['keys']]
                save(f,dict(j=j,sig=item['sig'],paths=menu,groups=groups))
                if j%64==0:print(j,round(elapsed()-at),watch())
    schedule(range(int(a),min(int(b),len(tasks))),int(n),worker)
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    else:run(*sys.argv[1:])
