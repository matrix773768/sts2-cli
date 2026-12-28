from target2 import *
def invariant(v):
    d=decode(v)
    return {k:q for k,q in v.items()if k not in ['ns','D','I','wall','ZC']}|dict(metrics={k:q for k,q in d.items()if k not in ['total','generate','chance','net','back','order','extra_first','extra_groupNs','extra_prep']})
def battle():
    rows=rootset(CASES+['31346','14146','32746','163'])
    tags=['v7','v8'];out=[]
    with service('v7')as p,service('v8')as q:
        handles=dict(v7=p,v8=q)
        cfg=search(mode=8,cost=210000,group=4)
        for i,r in enumerate(rows):
            x=r['rank']
            ref=None;diff={}
            for j in range(4):
                for a in tags[::1-2*((j+i)%2)]:
                    h=handles[a]
                    v=quote2(h,r,cfg)
                    key=invariant(v)
                    if ref is None:ref=key
                    assert ref==key,(x,j,a)
                    out.append(dict(build=a,rank=x,rep=j,wall=v['wall'],filter_collisions=sum(t[0]for t in v.get('ZC',[])),**decode(v)))
            print(x,*(round(median(v['wall']for v in out if v['rank']==x and v['build']==a)/1e6,2)for a in tags),out[-1]['filter_collisions'],flush=True)
    save('slab.gz',out)
    table('INDEX.csv',out)
def replay():
    with service('v7')as p,service('v8')as q:
        data=[]
        for i,r in enumerate(rootset()):
            for a,c in [('ordinary',search(mode=6,group=4)),('grouped',search(mode=8,group=1))]:
                flags=3
                v,w=(quote2(h,r,c,flags=flags)for h in [p,q])
                assert invariant(v)==invariant(w)
                data.append(dict(arm=a,case=r['rank'],digest=sha(raw(invariant(v))),events=len(v['U']),laws=len(v.get('O',[])),filter=w['ZC'][0][0]))
        print(len(data),sum(v['events']for v in data),sum(v['laws']for v in data),sum(v['filter']for v in data))
        save('slab-check.json',data)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
