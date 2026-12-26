"""Replay the selected finite policy and cross-check the actual distribution
on every drink node, including the local ordering of all physical triples."""
from timing5 import *
from pathlib import Path
from collections import Counter
def valid(k,level,root,three,ver,folder):
    a,b=three
    assert a.keys()==b.keys()
    for stamp0,q in a.items():
        assert stamp0==identity(q['t'],tuple(map(int,q['s'])))
        assert all(b[stamp0][v]==q[v]for v in ('detail','offered','s','t'))
    m=Machine(ver,folder);u=Delayed(real(k));visited=set();witness={};stats=Counter();rows=[]
    def suffix(s,name,t,expect):
        g,x=u.cast(s,name);q=identity(t,x)+'-'+name
        if q in witness:
            assert witness[q]['value']==str(expect);return
        file=q+'.txt'
        z=m.solve(g,x,t,0,55000000,430000,0,file)
        assert z['lo']==z['up']==str(expect),(name,z,expect)
        y=m.solve(g,x,t,2,55000000,430000,0,file)
        assert y['lo']==str(expect) and y['proof']==z['proof']
        witness[q]=dict(value=str(expect),states=z['proof'],hash=hashfile(folder/file),action=z['act'])
        stats['policies']+=1;stats['states']+=z['proof']
    @lru_cache(None)
    def walk(s,t):
        stamp=identity(t,s);r=a[stamp];visited.add(stamp)
        detail={int(k):F(v)for k,v in r['detail'].items()}
        action=r.get('a',r.get('action'))
        assert min(detail.values())==detail[action]
        if action in (PASS,OFFER):
            if action==PASS:
                suffix(s,'Skip',t,detail[PASS])
                return detail[PASS]
            cards={k:F(v) for k,v in r['offered'].items()}
            assert len(cards)==34 and len(catalog())==33
            happen=Counter()
            for triple in itertools.combinations(catalog(),3):
                chosen=min([*triple,'Skip'],key=lambda v:(cards[v],v=='Skip',v))
                happen[chosen]+=1
            value=F()
            for name,n in happen.items():
                suffix(s,name,t,cards[name])
                value+=F(n,5456)*cards[name]
            assert sum(happen.values())==5456 and value==detail[action]
            rows.append(dict(key=stamp,t=t,names=happen))
            return value
        g=u.host
        assert action in m.menu(g,s)
        price,draw,end,den,options=m.step(g,s,action)
        v=F(price)
        if not end or t>1:
            for n,next_s in options:
                if not done(next_s):v+=F(n,den)*walk(next_s,t-end)
        assert v==detail[action]
        return v
    try:
        ans=walk(u.start,level)
        assert root==identity(level,u.start)
        row=a[root]['detail']
        out=dict(rank=k,t=level,prefix=len(a),path=len(visited),offer=len(rows),suffix=len(witness),
                policy_states=stats['states'],value=str(ans),drink=row.get(str(OFFER)),discard=row[str(PASS)],at=now())
        store(folder/'witness.gz',dict(summary=out,policies=witness,menus=rows))
        print(out,flush=True)
        return out
    finally:m.close()
def unpack(k):
    if k==18642:
        f=[read(J/f'delayed/dtA/{k}-2-{i}.gz')for i in range(2)]
        return f[0]['root'],[x['memo']for x in f],'dt1'
    z=J/'delayed/dtB'
    cfg=[read(z/f'tiers{i}.json')for i in range(2)]
    assert cfg[0]['value']==cfg[1]['value']
    return cfg[0]['start'],[{p.stem:read(p)for p in (z/f'tiers{i}').glob('*.gz')}for i in range(2)],'dt2'
def main(k,tag):
    root,tables,ver=unpack(k)
    folder=J/f'delayed/{tag}/{k}'
    folder.mkdir(exist_ok=False,parents=True)
    valid(k,2,root,tables,ver,folder)
if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2])
