"""Separate binary for post-play counterfactuals. No link from the online executable."""
from local10 import word,grouped,rnd
from methods10 import *
from build10 import TOOLS,Z3s
from statistics import mean
PROBE=OUT/'target/release/examples/probe.exe'
def build():
    linker=read(Z3s/'build/prod/meta.json')['args'][6].split('=',1)[1]
    env=dict(os.environ,PATH=str(TOOLS)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(OUT/'target'),
             CARGO_BUILD_JOBS='1',TMP=str(OUT/'tmp'),TEMP=str(OUT/'tmp'),CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',
             CARGO_HOME=str(OUT/'cargo-home'),RUSTC=str(TOOLS/'rustc.exe'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=linker)
    subprocess.run([TOOLS/'rustfmt.exe','--edition','2021','--config','skip_children=true',HERE/'examples/probe.rs'],check=True,env=env,cwd=HERE)
    subprocess.run([TOOLS/'cargo.exe','build','--example','probe','--offline','--locked','--release','-j1'],check=True,env=env,cwd=HERE)
    assert hashfile(EXE)==load('matched/lock.json')['binary']
def inspect(h,g,s,q):
    m=menu(q)
    data=solve(h,'inspect',g,s,[*METHODS['D'],len(m),*sum(m,[])])
    count=Counter()
    cases=[]
    for tag,v in data:
        if tag=='R':
            j,t,i=v
            count[i]+=1
            continue
        assert tag=='S'
        i,key,orig,d,k,u,w,*line=v
        assert i==len(cases)and len(line)%4==0
        offers=[line[i:i+4]for i in range(0,len(line),4)]
        choices=[list(x[:2])for x in offers]
        vals=[x[2]+x[3]for x in offers]
        assert u<orig or u==d-1
        assert w<orig or w==k-1
        initial=min(vals[:orig])
        assert (u==0 or [key,*choices[u]]in q['changes'])
        cases.append(dict(key=key,n=orig,added=int(d!=0),different=int(d!=k),selected=int(u>=orig),ctrl=int(w>=orig),
            better=int(d!=0 and vals[d-1]<initial),both=int(d!=0 and all(offers[d-1][j]<min(x[j]for x in offers[:orig])for j in (2,3))),
            recognized=int(u>=orig and vals[u]<initial),ordinary=int(k!=0 and vals[k-1]<initial),
            control_recognized=int(w>=orig and vals[w]<initial),cost=(vals[u]-vals[w])/24000,
            cover=(initial-min(vals[:orig]+([vals[d-1]]if d else [])))/24000,
            ordinary_cover=(initial-min(vals[:orig]+([vals[k-1]]if k else [])))/24000,
            paths=choices,values=vals,D=u,K=w))
    if len(m)>1:
        assert sum(t['added']for t in cases)==q['inner_add']
        assert sum(t['selected']for t in cases)==q['inner_won']
    return dict(cases=cases,visits=data)
def narrow(h,price,g,s):
    data=solve(h,'narrow',g,s,METHODS['q'])
    states=[list(v[1:])for tag,v in data if tag=='N']
    proposals=[dict(stats=v[1:5],paths=[list(t)for t in zip(v[5::2],v[6::2],strict=True)])for tag,v in data if tag=='P']
    for a,r in zip('pq',proposals):
        q=query(price,g,s,METHODS[a])
        assert r['paths']==menu(q)
    paths=[]
    for p in proposals:
        for a in p['paths']:
            if a not in paths:paths.append(a)
    # Frozen one-step inner policy. Common, disjoint root locations.
    vals,stats=rescore(price,g,s,config(2,n=64,salt=0x1369a1),paths)
    assert not stats['cuts']
    return dict(states=states,proposals=proposals,paths=paths,vals=vals)
def collect():
    ids=load('costs/lock.json')['ids']
    with subprocess.Popen([PROBE],stdin=-1,stdout=-1,text=True,bufsize=1)as h,engine()as t:
        for k in ids:
            dest='trace/diag/'+k+'.gz'
            if (OUT/dest).exists():continue
            g,s=root(k);q=load('diag/'+k+'.gz')['D']
            inner=inspect(h,g,s,q)
            control=narrow(h,t,g,s)
            store(dest,dict(inner=inner,control=control))
            print('trace',k,len(inner['cases']))
        for batch in ('trial','matched'):
            lock=load(batch+'/lock.json')
            for i,v in enumerate(lock['sample'][1:],1):
                k=v['rank'];dest='trace/'+batch+'/'+k+'.gz'
                if (OUT/dest).exists():continue
                sample=load('observed/'+k+'/D-0.gz')
                g,s=SimpleNamespace(code=sample['code']),sample['state']
                q=load(batch+'/'+str(i)+'.gz')['results']['D']['quotes'][0]
                store(dest,inspect(h,g,s,q))
        h.stdin.close()
        assert h.wait()==0
def wide():
    from wide10 import assess
    with subprocess.Popen([PROBE],stdin=-1,stdout=-1,text=True,bufsize=1)as h,engine()as t:
        print(table('WIDE.csv',assess(h,t)))
        h.stdin.close()
        assert h.wait()==0

def summarize():
    rows=[];ctrl=[]
    for batch in ('diag','matched','trial'):
        if batch=='diag':items=[(roots(k)['meta'],None)for k in load('costs/lock.json')['ids']]
        else:items=[(v,i)for i,v in enumerate(load(batch+'/lock.json')['sample'][1:],1)]
        for meta,i in items:
            k=meta['rank'];buf=load('trace/'+batch+'/'+k+'.gz')
            if i is None:
                inner=buf['inner'];next_q=None
                y=buf['control'];p=y['proposals'];s=y['states']
                def best(j):return min(y['vals'][y['paths'].index(t)]for t in p[j]['paths'])
                ctrl.append(dict(room=meta['room'],rank=k,active=int(bool(p[1]['stats'][3])),
                    nodes_new=len(set(s[1])-set(s[0])),nodes_signal=len(set(s[1])-set(s[2])),
                    moves_new=sum(t not in p[0]['paths']for t in p[1]['paths']),moves_signal=sum(t not in p[2]['paths']for t in p[1]['paths']),
                    B_C=(best(0)-best(1))/64000,flat_C=(best(2)-best(1))/64000))
            else:
                inner=buf
                data=load(batch+'/'+str(i)+'.gz')['results']
                quotes=data['D']['quotes']
                next_q=quotes[1]if len(quotes)>1 else None
            c=Counter();c['requests']=len(inner['cases'])
            for z in inner['cases']:
                for a in 'added different selected ctrl better both recognized ordinary control_recognized cost cover ordinary_cover'.split():
                    c[a]+=z[a]
                observed=bool(next_q and next_q['key']==z['key'])
                executed=bool(observed and z['paths'][z['D']]==menu(next_q)[next_q['winner']])
                c['observed']+=observed
                c['extra_hit']+=observed and z['selected']
                c['extra_played']+=executed and z['selected']
                c['confirmed_played']+=executed and z['recognized']
                c['confirmed_saved']+=executed and z['recognized']and data['D']['loss']<data['K']['loss']
            rows.append(dict(batch=batch,rank=k,room=meta['room'],**c))
    return rows,ctrl
if __name__=='__main__':
    if 'neural' in sys.argv:
        from proba10 import measure
        with subprocess.Popen([PROBE],stdin=-1,stdout=-1,text=True,bufsize=1)as h,engine()as t:
            for name,rows in measure(h,t).items():print(table(name+'.csv',rows))
            h.stdin.close()
            assert h.wait()==0
        sys.exit()
    if 'wide' in sys.argv:
        wide()
        sys.exit()
    build();collect()
    t,z=summarize()
    print(table('INTERNAL.csv',t),table('PREFIX.csv',z))
