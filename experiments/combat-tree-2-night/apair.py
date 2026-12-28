"""Lossless transformations measured in the same release host and on inherited public states."""
from indexcost import *
def clean(x):
    return dict(score=x['D'][0][:10],work=x['D'][0][16:27],nodes=x['D'][0][28:31],acts=x['F'])
def run():
    out=[]
    with service('v8')as p,service('v9')as q:
        for j,r in enumerate(rootset()):
            x=r['rank']
            for arm,c,n in [('A',replace(handle('D1'),safety=20000),1),('C',search(mode=8,group=4),1)]:
                if arm=='A' and x in CASES[:2]:n=2
                for wave in range(n):
                    ref=None
                    for tag,h in [('v8',p),('v9',q)][::1-2*((j+wave)%2)]:
                        cfg=replace(c,depth=wave+1)if arm=='A'else c
                        start=cpu(h);v=quote2(h,r,cfg);end=cpu(h)
                        key=invariant(v)
                        if ref is None:ref=key
                        assert ref==key,(j,r['rank'],arm)
                        d=decode(v)
                        if arm=='A':
                            source=get('matrix/v1/'+x+'-A.gz')if wave==0 else get('base/'+x+'-D2.gz')['run']
                            assert v['F']==source['F']and v['D'][0][:10]==source['D'][0][:10]
                        out.append(dict(build=tag,rank=x,room=r['room'],arm=arm+str(wave+1),wall=v['wall'],cpu=end-start,
                                        collisions=v['ZC'][0][0],finger=sha(raw(key)),**d))
            print(j,x,'ok',flush=True)
    save('equal.gz',out)
    table('DENSE-PAIR.csv',out)
def results():
    for source in ['slab.gz','equal.gz']:
        z=get(source)
        for a in sorted({v.get('arm','speed') for v in z}):
            rs=[x for x in z if x.get('arm','speed')==a]
            for tag in sorted({v['build']for v in rs}):
                group=[v for v in rs if v['build']==tag]
                print(a,tag,len(group),*[round(fmean(y[k]for y in group)/1e6,2)for k in ['wall','total','generate','extra_prep']],
                   sum(x.get('collisions',x.get('filter_collisions',0)) for x in group))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
