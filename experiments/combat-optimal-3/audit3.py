from decide3 import *
from play3 import slim,host
def verify_group(tag,groups):
    lab=Lab();cfg=read(K/'lock.json')['cfg'];host.boot(K/f'audit/{tag}')
    assert cfg==[host.bb.config('P'),host.bb.config('RC')]
    for i,a in groups:
        target=K/f'audit/rows/{cell(i,a)}.gz'
        if target.is_file():continue
        rows=[]
        for s,j,k,h in read(K/'design.json')['pairs']:
            if i!=j:continue
            f=read(rawfile(i,a,s));n=seed(s,i,a)
            assert (f['i'],f['a'],f['master'],f['k'])==(i,a,s,k)
            if not a:assert h==f['init']
            fresh=not rows
            for arm,cap in [('P',192),('W',2816)]:
                w=f[arm];assert w['world']==n and w['por']['cap']==cap and not w['por']['counts'][0]
                assert all(log['stats']['steps']<=cap for log in w['log'])
                v=lab(seed=n,init=True,actions=w['tape']);c=Counter()
                assert sha(raw(v[0]))==f['init']
                g,loss,hist=replay(n,v,c);assert rid(g)==k and c['win']+c['death']==1
                end=w['end'][0];assert end==[bool(c['win']),v[-1]['settled']]
                assert loss==(70-end[1]if end[0]else 64)
                if fresh:
                    u,_=host.play(n,arm);z=slim(u)
                    for field in ['status','steps','tape','end','world']:assert raw(w[field])==raw(z[field])
                    for x,y in zip(w['log'],z['log'],strict=True):
                        for field in ['scores','options','step','chosen','actor','score_only']:assert x.get(field)==y.get(field),(n,arm,field)
                rows.append(dict(i=i,a=a,master=s,root=k,arm=arm,loss=loss,win=c['win'],c=c,digest=sha(raw(v)),steps=len(w['tape']),history=sha(raw(hist)),tape=sha(raw(w['tape'])),regen=fresh,wall=w['time']['wall'],cpu=w['time']['cpu']))
        put(target,rows);print(i,a,len(rows),now(),flush=True)
    lab.close()
if __name__=='__main__':
    verify_group(sys.argv[1],cases()if len(sys.argv)==2 else [(0,a)for a in [29,30,31]])
