"""Sealed TREE-3 case only. The case is not a donor or a migration row."""
from match4 import *
def regression():
    x=lock()
    r=get(H/'roster.gz')['data']['transfer'][45]
    arch=get(H/'case1/key-45.gz')
    assert all(r['master']not in {a['master']for a in group(k)}for k in get('design.json')['input'])
    b=get('selection.json')['b']
    rows=[];raws=[]
    def emit(model,phase,u,col):
        seq=u['a'][:u['n']]
        if phase=='prior':seq=seq[:u['init']]
        a=next(a for a in seq if a[1:3]==[265,3])
        c=next(a for a in seq if a[1:3]==[2565,3])
        rank=sorted(seq,key=lambda a:a[col])
        rows.append(dict(model=model,phase=phase,focus=a[col]/1e9,split=c[col]/1e9,split_minus_focus=(c[col]-a[col])/1e9,
            focus_rank=rank.index(a)+1,split_rank=rank.index(c)+1,first=rank[0][1],n=len(rank)))
    for seed in SEEDS:
        names=[str(seed)];paths=[model(seed)]
        for method in ['J','F','K','T','Q','R','V']:
            name='a'+method+str(seed);d=OUT/'weights'/name
            for epoch in ([1,2,3,4]if method in ('J','F','K')else [4]):
                names.append(name+'@'+str(epoch))
                paths.append(d/(f'ep{epoch}.bin'if epoch<4 else 'model.bin'))
                assert digest(paths[-1])==get(d/'meta.json')['history'][epoch-1]['sha']
        with subprocess.Popen([exe('v1'),G1],env=dict(os.environ,MODELS_N5=os.pathsep.join(map(str,paths))),stdin=-1,stdout=-1)as p:
            state=arch['s']
            h=head(p,r,0,58,list(range(5,5+len(paths))),state)
            assert h['idx']==arch['actions']['E']['ix']==9
            for a,e in zip(h['a'],arch['actions']['E']['F'],strict=True):
                assert a[1:3]==e[2:4]and a[8]==e[8] and abs(a[9]-e[-1])<=1
            if seed==51:emit('E58','prior',h,8);emit('E58','tree',h,9)
            own=[]
            for j,name in enumerate(names):
                emit(name,'prior',h,23+2*j);emit(name,'fixed',h,24+2*j)
                z=head(p,r,5+j,b,state=state);own.append(z)
                emit(name,'tree',z,9)
            p.stdin.close()
            assert p.wait()==0
            raws.append(dict(names=names,h=h,own=own))
    hist=defaultdict(list)
    for j in range(16):
        for k,g in get(H/f'case1/45-{j}.gz')['result'].items():
            hist[k].append(sum(max(0,x-y)for step in g['trace']for x,y in step[3]))
    print({k:mean(v)for k,v in hist.items()})
    save('regression.gz',dict(sha=digest(H/'case1/key-45.gz'),raw=raws,hist=hist))
    table('TRANSFER45.csv',rows)
    for a in rows:
        if 'J'in a['model'] and a['phase']=='prior':print(a)
if __name__=='__main__':regression()
