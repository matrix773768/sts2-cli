"""Use the two missed tactical actions as development regressions only."""
from anchorbatch2 import *
from dataclasses import replace
def study(c,index):return replace(c,por=c.por%1000+index*1000)
def seq(d):return list(d['word'].to_bytes(d['length'],'little'))
def summary(v):
    d=decode(v);m=dist2(v)
    return dict(word=seq(d),quote=d['quote']/1e9,n=d['m'],edges=d['edges'],raw=d['raw'],commit=d['exact'],d1=d['d1'],
        d2=d['d2'],far=d['extra_far'],risk=d['issue'],reach1=m['reach1'],reach2=m['reach2'],fixed=m['fixed0'],group=m['group0'],paid=m['paid'],future=m['future'])
def hard(k):
    v=get('north/'+k+'-Tree.gz')
    return v['initial'],Setup(**v['cfg'])
def pilot(tag='v40',directory='pause',indices='0,1,2,3,4,5,7'):
    with service(tag)as h:
        for k in ('19706','46_8'):
            if '_'in k:r,c=hard(k)
            else:r=next(x for x in roots()if x['rank']==k);c=limb(58)
            for i in map(int,indices.split(',')):
                name=f'{directory}/open-{k}-{i}.gz'
                if not (OUT/name).exists():
                    v=quote2(h,r,study(c,i),33)
                    z=summary(v)
                    if '_'not in k:z['paid0']=expense(h,r,study(c,i),get(f'transfer/solo/{k}-0.gz')['salt'])['paid']
                    save(name,dict(z=z,v=v))
                z=get(name)['z'];print(k,i,z['word'],round(z['quote'],2),z.get('paid0','-'),z['n'],z['raw'],z['commit'],round(z['reach1'],3),round(z['reach2'],3),flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
