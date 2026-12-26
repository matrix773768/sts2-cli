from ctx5 import *
show=trial4.show
ARMS={'C1':10,'K':12,'S':13,'D2':2}
PILOT='P10 976065 961382 955071 959483 P03'.split()
def query(u,r,mode,reset=1,cap=2000000):
    return trial4.parse(u.ask(trial4.query(r['st'],r['hp'],r['mask'],2,mode,cap,reset)))
def measure(u,r,mode):
    gate()
    p=query(u,r,mode)
    assert p['path']
    def repeats(reset):
        n=min(320,max(3,round(60000000/max(1,p['ns'])))) if reset else 128
        times=[];a=clock2(u);start=time.perf_counter_ns()
        msg=trial4.query(r['st'],r['hp'],r['mask'],2,mode,reset=reset)
        for j in range(n):
            q=trial4.parse(u.ask(msg))
            assert [q[k]for k in ('path','v','fallback','trigger')]==[p[k]for k in ('path','v','fallback','trigger')],q
            times.append(q['ns'])
        dt=time.perf_counter_ns()-start;cpu=cost2(a,clock2(u))
        return dict(n=n,ns=sorted(times)[n//2],wall=dt,times=times,clock=cpu)
    cold=repeats(1);warm=repeats(0)
    return dict(p=p,cold=cold,warm=warm)
def execute(tag,part,arms,names):
    rows={r['name']:r for f in ['dev.gz','new.gz']if (Z5/f).exists()for r in read(Z5/f)if 'st'in r}
    u=Engine5(tag);frozen=Engine4('chain')
    try:
        for j,name in enumerate(names):
            r=rows[name]
            ref=query(frozen,r,10);ours=query(u,r,10)
            assert all(ref[k]==ours[k]for k in ref if not k.endswith('ns')),name
            if j==1 and part=='pilot':
                q=query(u,r,12,cap=1);assert q['fallback']==1 and q['path']==ref['path']and q['v']==ref['v']
                put5('rescue.json',dict(c1=ref,test=q))
            n=j%len(arms)
            for k in arms[n:]+arms[:n]:
                path=f'{part}/{name}-{k}.gz'
                if (Z5/path).exists():continue
                a=ARMS[k]
                info=measure(frozen if k=='C1' else u,r,a);p=info['p']
                if p['trigger']:
                    q=query(frozen if k=='C1'else u,r,a,2)
                    assert q['path']==p['path']and q['v']==p['v']
                    info['events']=q.get('events',[])
                info.update(name=name,arm=k,root=r['public'],tag=tag)
                put5(path,info)
                print(name,k,show(p['path']),round(p['v'],4),p['trigger'],p['windows'],p['pool'],p['extra_nodes'],p['extra_edges'],p['miss_cache'],info['cold']['ns']/1e6,info['warm']['ns']/1e6,p['fallback'])
    finally:u.close();frozen.close()
if __name__=='__main__':
    execute('joint','pilot',['C1','K','S'],PILOT)
