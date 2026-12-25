"""Cold proof controls for isolated donor snapshots. Entry is captured strictly before arm execution."""
from nmenu import *
import exportpanel as xp
def check(tag,build,quota='16',alt='N192m3'):
    q=int(quota);assert q>=16
    folder=T/'restore'/tag
    source,roster=xp.roster('b2',2048)
    index={x['world_key']for x in roster[:q]+roster[1024:1024+q]}
    cases=defaultdict(list)
    for x in roster:
        if x['world_key'] in index:cases[x['world_key']].append(x)
    for m in cases:
        cases[m].sort(key=lambda x:int(x['j']))
        if len(cases[m])>3:
            # Keep first, last and the initial sentinel if present. No performance or output filtering.
            cases[m]=[x for i,x in enumerate(cases[m]) if i in (0,len(cases[m])-1) or (int(x['rank'])-1)%1024<q]
    prepare(folder,build,dict(sample=sig(cases),check=alt))
    boot(folder)
    seen=Counter();rows=[]
    for m,group in cases.items():
        x=source[m];a=xp.getdata(x);last=0
        for rec in group:
            checktime(900)
            i=int(rec['rank']);j=int(rec['j'])
            b=poentry.encounter(a,j);v=xp.bound(m,x,j,a)
            assert all(v[k]==rec[k] for k in v)
            steps=len(b['prefix'])
            assert steps>last
            for arm in ('P',alt):
                c=policy(arm)
                cold=battle(b,c);hot=battle(b,dict(c,nshare=True))
                assert cold['verified'] and hot['verified'] and cold['verification']==hot['verification']=='FULL'
                target=last if arm=='P' else steps
                restore=hot['world']['nrestore']
                assert restore[0]==target,(m,j,restore,target)
                one=identity(cold);pair=identity(hot)
                if one!=pair:
                    save(folder,f'{i}-{arm}-cold',cold);save(folder,f'{i}-{arm}-warm',hot)
                    raise AssertionError((i,j,b['enc'],arm,[k for k in one if pair[k]!=one[k]]))
                if arm=='P' and v['origin']=='deep1':
                    assert one==identity(from_deep('fight',int(rec['deep_i']),'P'))
                seen[(rec['origin'],b['act'],b['room'])]+=1
                rows.append(dict(rank=i,arm=arm,binding=v['entry_key'],tape=sig(hot['world']['tape']),reuse=restore,steps=steps,
                           origin=rec['origin'],cell=[b['act'],b['room']],cold=one,hot=pair,source=x[4]))
            last=steps
        print(now(),build,len(rows),len(group),flush=True)
    assert len(seen)==16 and any(0<z['reuse'][0]<z['steps']for z in rows),seen
    put(folder/'passed.gz',dict(schedule=cases,rows=rows,at=now(),source=fh(Path(__file__)),engine=binary(build),cfg=policy(alt)))
    print('matched',len(rows),'pairs',sum(0<z['reuse'][0]<z['steps'] for z in rows),'incremental',now())
def run(task,*args):
    {'snapshot':check}[task](*args)
