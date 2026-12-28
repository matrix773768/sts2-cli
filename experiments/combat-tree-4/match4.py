"""Precommitted migration. Common-key actual replanning. No topology shared in timed runs."""
from panel4 import *
def layout():
    sel=get('selection.json');best=sel['selected'];b=sel['b']
    assert not sel['gate']
    names=models4(best)
    def idm(a):return names.index(a)+5
    match=dict(G=[0,0],Glegacy=[-1,0],E58=[0,58])
    for seed in SEEDS:
        suf=str(seed);m=idm(seed);s=idm('a'+best+suf);f=idm('aF'+suf)
        for a,config in dict(M0=[m,0],D=[s,0],Fd=[f,0],M50=[m,50],S=[s,b],Ftree=[f,b]).items():match[a+suf]=config
        if b!=50:match['S50'+suf]=[s,50]
    return names,match
def csvout(name,rows):
    o=io.StringIO()
    w=csv.DictWriter(o,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return save(name,o.getvalue().encode())
def define():
    pins()
    models,arms=layout()
    data={};csvs={}
    for name in ['test','weak','native']:
        plan=[]
        for i,r in enumerate(group(name)):
            for k in range(1 if name=='native'else 4):
                ticket=0 if name=='native'else number('T4.migrate',name,r['entry'],k)
                plan.append([i,k,ticket,r['master'],r['entry']])
        data[name]=plan
        csvs[name]=csvout('lock/'+name+'.csv',[dict(world=w,entry=e,condition=t,seed=z)for i,k,t,w,e in plan for z in SEEDS])
    reg=get(B/'native-registry.gz')['rows']
    blocked={r['master']for a in get(H/'roster.gz')['data'].values()for r in a}|{r['master']for r in group('native')}
    later=[]
    for name in ['transfer','review']:
        for r in get(B/f'{name}/selection.gz')['real']:
            v=reg[r['i']]
            assert v['seed']==r['world'] and v['role']==name
            if r['act']in (2,3)and v['master']not in blocked:later.append(dict(r,master=v['master'],source=name))
    assert len(later)==29
    print(save('lock.json',dict(time=now(),data=data,later=later,models=models,modelSHA=[digest(Path(f))for f in weights(models).split(os.pathsep)],
        arms=arms,csv=csvs,tags=['P','E58','M5051','M50173','r','S51','S173'],external='natural at registered physical combat only. Key=0 P, r and all. No hidden input.',
        grid='First ticket both seeds every Normal/Weak. Coincident prefix exact reuse. E and S follow actual own continuation.',
        policy='S at 50 work as M50, J chosen before migration, both chains. Main E58:S, 0.3 HP, CI>0 and time .90-1.10, require Ftree comparison. No retuning or replacement. Incomplete pairs reported, no success declaration. Preserve rollbacks. Same root before execution, full initial slate, fixed E topology + autonomous search.',
        hashes={p.name:digest(p)for p in HOME.iterdir()if p.suffix in ('.py','.rs')},selection=digest(OUT/'selection.json'),
        diag=digest(OUT/'diag01/plan.json'),design=digest(OUT/'design.json'),training=digest(OUT/'before-training.json'))))
def lock():
    pins()
    x=get('lock.json')
    assert x['modelSHA']==[digest(Path(f))for f in weights(x['models']).split(os.pathsep)]
    for f,h in x['hashes'].items():assert digest(HOME/f)==h
    return x
def snapshots():
    x=lock()
    for name in ['test','weak']:
        arr=group(name)
        def fn(i,p):
            r=arr[i]
            z=cuts(p,r,[7,8],get('selection.json')['b'])
            return dict(entry=r['entry'],z=z)
        lanes(name+'-pre',x['models'],fn,len(arr))
        print(name,len(arr))
def migrate():
    x=lock()
    for name in ['test','weak']:
        arr=group(name);plan=x['data'][name]
        def fn(j,p):
            i,k,t,w,e=plan[j];r=arr[i]
            pre=get(f'{name}-pre/{i}.gz');assert pre['entry']==e==r['entry']
            games={}
            for a in rotation(x['arms'],j):games[a]=timed(p,r,t,*x['arms'][a])
            root=pre['z']
            for label,top in [('E58',root['h']),('G',root['d'])]+[(arm+str(z),root['normal'][n][field]) for n,z in enumerate(SEEDS)for arm,field in [('S','q'),('D','d')]]:
                assert tape(games[label])[0]==[top['path'],top['l']]
            grid={}
            if not k:
                for seed in SEEDS:
                    a='S'+str(seed)
                    e0=tape(games['E58'])[0];s0=tape(games[a])[0]
                    if e0==s0:continue
                    es=play(p,r,t,*x['arms'][a],force=e0)
                    se=play(p,r,t,force=s0)
                    for v,w0 in [(es,games['E58']),(se,games[a])]:
                        check(v)
                        assert v['X'][0][2:]==[w0['T'][0][k0]for k0 in (3,22,17)]
                    grid[a]=dict(es=es,se=se)
            return dict(world=w,i=i,k=k,t=t,entry=e,games=games,grid=grid)
        lanes(name,x['models'],fn,len(plan),6)
        print(name,len(plan))
if __name__=='__main__':
    for action in sys.argv[1:]:globals()[action]()
