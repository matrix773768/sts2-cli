"""Action intersections on autonomous paths. Count once per shared visit state;
mass weights are under the less ablated policy, never counterfactual future labels."""
from lab8 import *
from concurrent.futures import ProcessPoolExecutor
def read(arm,name):
    prefix='long'if arm=='D21'else'ablate'
    path=W/prefix/arm/name
    assert digest(path)==get(path.with_suffix('.ok'))['sha']
    d={}
    with gzip.open(path,'rb')as stream:
        for line in stream:
            if line.startswith(b'P '):
                _,key,*t=line.split()
                k=(key,tuple(t[:15]))
                assert k not in d
                d[k]=(t[16],t[17],float(t[15]),t[0]==b'0'and t[14]==b'0')
    return d
def compare(job):
    a,i,more,less=job
    guard();name=f'{a}-{i}-{i+4}.gz'
    x=read(more,name);y=read(less,name)
    result=defaultdict(Counter)
    for k,(action,pin,m,start)in x.items():
        v=result[k[0].decode()]
        v['seen']+=1
        if k in y:
            v['common']+=1
            diff=int(y[k][:2]!=(action,pin))
            v['changed']+=diff;v['mass']+=m*diff
            if start:v['initial']+=m*diff
    return [dict(a=a,hp=k,first=more,after=less,seen=v['seen'],common=v['common'],changed=v['changed'],
                 visits=v['mass'],opening=v['initial'])for k,v in sorted(result.items())]
def main():
    start=tick('cut',True)
    specs={'D20':'D21','D10':'D20','D00':'D10','F00':'D00','K21':'D21'}
    opt={(int(x['a']),x['hp']):F(x['opt'])for x in rows(REF)}
    vals={(int(x['a']),x['hp'],x['method']):F(x['cost'])for name in ['LONG','ABLATE']for x in rows(D/(name+'.csv'))}
    jobs=sorted((a,i,specs[m],m)for a in set(a for a,k in opt) for m in specs for i in (0,4,8)if (a,'39.47',m)in vals)
    with ProcessPoolExecutor(3)as pool:
        records=[q for z in pool.map(compare,jobs)for q in z]
    for r in records:
        p=r['a'],r['hp']
        before=vals[p[0],p[1],r['first']] - opt[p];loss=vals[p[0],p[1],r['after']]-opt[p]
        assert min(before,loss)>=0
        r.update(before=float(before),loss=float(loss),delta=float(loss-before),vsD21=float(loss-vals[p[0],p[1],'D21']+opt[p]))
    assert len(records)==636
    table('CUTS',records)
    out=[]
    for arm in specs:
        subset=[r for r in records if r['after']==arm]
        mean=lambda k:st.fmean(r[k]for r in subset)
        high=max(subset,key=lambda x:x['delta']);low=min(subset,key=lambda x:x['delta'])
        out.append(dict(arm=arm,n=len(subset),before=mean('before'),regret=mean('loss'),delta=mean('delta'),
          seen=sum(r['seen']for r in subset),common=sum(r['common']for r in subset),flips=sum(r['changed']for r in subset),
          opening=mean('opening'),worse=sum(r['delta']>0 for r in subset),better=sum(r['delta']<0 for r in subset),
          max=high['delta'],at=str(high['a'])+'/'+high['hp'],min=low['delta'],where=str(low['a'])+'/'+low['hp']))
        print(out[-1])
    table('M2',out);tick('cut')
if __name__=='__main__':main()
