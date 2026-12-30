"""Independent calculations on immutable receipts, no query API or scheduler import."""
from activeenv import *
from collections import defaultdict
import math
def pick(s):
    return s['risk'][0][0]if s.get('risk')else s['j']
def once(o,m,q,full):
    b=o['before']
    a=o.get('after',b)
    if not o.get('paid',[True])[0]:
        assert b==a and o['hit']is None
        q['rolled']+=1
    for sides in [a,b]:
        for v,p,g,actual,gap,cnt,k in sides:
            if k==0:continue
            assert p>=0 and g>=-1.e-9 and abs(p+g-1)<1e-7
            assert abs(v-actual-gap-cnt*1000)<1e-4
            q['sums']+=1
    for pos,n,sh,end,src,records in o['records']:
        assert n==len(src)==len(set(src))<=3
        if records is not None:
            assert len(records)==n and n==len({raw(x['pub']['h'])for x in records})
            for y in records:
                assert min(y['bills'])==y['bills'][y['chosen']]or abs(y['bills'][y['chosen']]-min(y['bills']))<1.e-6
                assert abs(y['deep']-min(y['bills']))<1.e-5
                q['rotatable']+=int(len(set(y['bills']))>1)
                q['records']+=1
    op=o['order']
    if full:
        assert len(o['table'])==o['size']
        for _,j,_,bounds,score,meta in o['table']:
            if not bounds[1]:
                x=meta[-1]
                assert set(x)=={'pub','via','menu','first','base'}
                assert abs(min(v[2]for v in x['menu'])-x['base'])<1e-5
                if meta[4]:
                    assert o['records'][j][1]and all(s['pub']['h']!=x['pub']['h']for s in o['records'][j][-1])
                    if meta[10]:assert abs(min(meta[10])+meta[8])<1e-6
                q['blind']+=1
            else:
                assert len(meta)==3
        if m not in ('restore','known','blank','stop'):
            permitted=[v for v in o['table']if bool(v[3][1])==m.startswith('open')]
            assert op==(max(permitted,key=lambda x:(x[4],x[0]))[0]if permitted else None)
            q['ordered']+=1
    if op is None:
        assert 'paid'not in o
        return
    v,=[x for x in o['table']if x[0]==op]
    _,j,k,(l,h),score,meta=v
    w,margin=meta[:2]
    root=o['snap'][7]
    if h:
        estimate=w*(1+meta[2]/12)/(1+margin*.5)
    else:
        _,_,n,part,ok,prior,fit,pred,loss,choice,prices,view=meta
        directed=max(0,(pred-prior)*(1 if j==root else -1))if ok else 0.
        if m.startswith(('joint','shuffle','mask')):term=directed+.65*loss
        elif m in ('state','fit'):term=directed
        elif m=='action':term=loss
        else:term=0.
        estimate=(w*(1+term)/(1+margin*.5)+max(w*term-margin,0))/math.sqrt(n)
    if m not in ('blank','known'):assert abs(estimate-score)<1e-7,(m,estimate,score)
    q['selected']+=1
    assert o['paid'][2]>=0
    if not o['paid'][0]:return
    assert all(v==r for i,(v,r)in enumerate(zip(b,a,strict=True))if i!=j)
    if h:
        r,old,left,hit,weight,via,init=o['hit']
        assert l<r<h and 0.<=hit<=weight+1.e-9 and abs(left+weight-old)<1.e-8
        assert abs(a[j][1]-b[j][1]-hit)<1.e-8
        assert a[j][6]==b[j][6]+1
        q['cuts']+=1
    else:
        hit=o['hit']
        assert abs(a[j][1]-b[j][1])<1e-10 and b[j][6]==a[j][6]
        assert abs(min(hit['bills'])-hit['deep'])<1e-5
        if view is not None:assert all(hit[z]==view[z]for z in view)
        assert abs(w*1000*(hit['deep']-hit['base']-prior)-(a[j][3]-b[j][3]))<1e-4
        q['paid_menus']+=1
    assert abs((a[j][0]-b[j][0])-(a[j][3]-b[j][3])-(a[j][4]-b[j][4]))<1e-4
def group(study):
    import verifyss
    counts=Counter()
    for t in get(study+'-bound.json')['items']:
        key=t['key'];data=get(study+'/'+key+'.gz')['runs']
        base=data['same']['s']
        for name,x in data.items():
            s=x['s']
            assert [v[0]for v in s['menu']]==t['menu']
            assert t['menu'][s['j']][0]==x['action']
            if name!='ref':
                assert t['menu'][pick(s)]==t['menu'][t['pre'][name]]
                assert t['menu'][s['j']]==t['menu'][t['post'][name]]
            notes=(s.get('ss')or{}).get('orders')
            if name in ('ref','restore'):
                assert all(s[k]==base[k]for k in ('j','menu','risk','fuel','commits','nodes','columns'))
                counts['identical']+=1
            if notes is not None:
                for i,o in enumerate(notes):
                    try:
                        once(o,name,counts,study=='medium'or name=='restore')
                        if i==0:
                            initial=data['restore']['s']['ss']['orders'][0]
                            assert all(initial[k]==o[k]for k in ['snap','before','size'])
                        else:
                            assert notes[i-1]['after']==o['before']
                            assert notes[i-1]['snap'][5]+notes[i-1]['paid'][2]==o['snap'][5]
                        counts['snapshot']+=1
                    except Exception:
                        info(key,name,i);raise
            verifyss.decision(dict(s,ss=None)if notes is not None else s,counts)
            counts['r12']+=1
    info(study,dict(counts))
    return counts
if __name__=='__main__':group(sys.argv[1])
