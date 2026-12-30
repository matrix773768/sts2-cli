"""Rebuild measurements from raw menus and sealed predictions, then compare to the producer."""
from envcx import *
import gzip,copy,math,csv
from statistics import mean
from collections import defaultdict
def part(g):
    return orjson.loads(gzip.decompress((OUT/'results'/g).read_bytes()))
def close(x,y):
    assert math.isfinite(x)and math.isfinite(y)and abs(x-y)<=1.e-6,(x,y)
def membership():
    import panelss
    b=get('roles.json');seen=set();reg=nine.old.get('registry.json')['worlds']
    exclude={r['i']for r in ro.get('sample.json')['split']['retest']}
    assert sorted(exclude)==b['excluded']
    used={}
    for g,rows in b['groups'].items():
        for id,t in rows.items():
            i=t['i'];assert i not in exclude and id==t['id']
            world=reg['dev'][i]
            assert t['donor']==sha(raw(world))[:16]
            assert t['prefix']==digest(nine.old.OUT/f'p2/dev/{i:04}.gz')
            for a in panelss.register8.ids.four(world):assert used.setdefault(a,(g,i))==(g,i)
    for cat,donors in reg.items():
        if cat=='dev':continue
        assert not any(panelss.register8.ids.four(w)&used.keys()for w in donors)
    for q in get('sample.json')['check']:
        assert q['i']not in b['online_exclude']and q['group']=='held'and q['i']not in seen
        seen.add(q['i'])
    assert len(seen)==32 and len(used)==608
    return dict(aliases=len(used),prior=len(exclude),worlds=len(seen))
def assert_packet(a,S,T):
    def hand(i):
        b=a['rows'][i][4];assert not b['end']
        return tuple(sorted(tuple(t)for t in b['pub']['h']))
    source={hand(i)for i in S};target={hand(i)for i in T}
    assert len(source)==len(S)and not source&target
    def view(i):return {k:a['rows'][i][4][k]for k in ['pub','menu','first','base','via']}
    return [[dict(view(i),**{k:a['rows'][i][4][k]for k in ['deep','bills','chosen']})for i in S],[view(i)for i in T]]
def check_split(arm,seen):
    order=sorted(seen)
    total=0.
    for n,i in enumerate(order):
        l,h=arm['rows'][i][:2]
        left=0 if n==0 else .5*(arm['rows'][order[n-1]][1]+l)
        right=1. if n+1==len(order)else .5*(h+arm['rows'][order[n+1]][0])
        assert left<=l+1e-9 and right>=h-1e-9
        total+=right-left
    close(total,1.)
def masked():
    from sendcx import forecast,models
    from sparse import focus
    from stream import encoder
    from checkfeatures import match
    from blind import alter
    votes=get('receipts/locked/commit.json');orders=get('orders/h.gz')
    assert set(votes['rows'])==set(orders)
    assert votes['nets']==sha(orjson.dumps(models()))
    count=Counter();mae=defaultdict(list);weight=defaultdict(list)
    expected={}
    sv=part('locked.gz')
    for v in sv['dense']:
        if v['k']==3 and v['both']and v['m'] in ('V4','fit'):expected[v['key'],v['j'],v['m']]=v['mae']
    sp={(v[0],v[1],v[3]):v for v in sv['sparse']if v[2]==3 and v[4]=='p'and v[3]in ('V4','fit','V0')}
    del sv
    verified=False
    with forecast(models())as ask,encoder()as encode:
        for n,key in enumerate(sorted(orders)):
            a=source('h',key)['data']['arms']
            P=OUT/f'receipts/locked/{key}.gz'
            assert digest(P)==votes['rows'][key]
            out=read(P)
            fixed={};pool={};picks=[];answers=[]
            group=defaultdict(list)
            for spec,y in zip(orders[key],out['pred'],strict=True):
                j,rot,kind,k,S,T=spec
                h=a[j];b=lambda i:h['rows'][i][4]
                seq=pool.setdefault((j,rot,kind),[])
                assert S[:len(seq)]==seq and len(S)<=k
                pool[j,rot,kind]=S
                if not kind:assert fixed.setdefault(j,T)==T
                count['conditions']+=1
                if not k and T:
                    assert y['V0']==y['fit']==y['mean'] and y['V1']==y['V4']
                    count['static']+=1
                if k!=3:continue
                p=assert_packet(h,S,T)
                if n%37==0:
                    picks.append(p);answers.append(y)
                    seen=p[0]
                    swap=alter(seen,'rot')
                    even=alter(seen,'act')
                    for old,moved,act in zip(seen,swap,even,strict=True):
                        assert old['menu']==moved['menu']==act['menu']
                        assert sorted(old['bills'])==sorted(act['bills']) and old['deep']==act['deep']
                        assert act['bills'][act['chosen']]==min(act['bills'])
                        count['swaps']+=1
                    close(sum(t['deep']-t['base']for t in seen),sum(t['deep']-t['base']for t in swap))
                    if T:
                        poisoned=copy.deepcopy(h)
                        for i in T:
                            poisoned['rows'][i][4].update(deep=-876,bills=[-700],chosen=892,times=[888],work=[-5],seed=13)
                        assert p==assert_packet(poisoned,S,T)
                        count['poisoned']+=1
                        if S and not verified:
                            for u,v in [(S+S[:1],T),(S,T+S[:1])]:
                                try:assert_packet(h,u,v)
                                except AssertionError:count['rejected']+=1
                                else:raise AssertionError('bad source accepted')
                            verified=True
                dy=mean(b(i)['deep']-b(i)['base']for i in S)if S else 0.
                by=mean(b(i)['base']for i in S)if S else 0.
                for i,l in enumerate(T):
                    r=b(l)
                    close(max(0.,r['base']+dy+(.5*(by-r['base'])if S else 0.)),r['base']+y['fit'][0][i])
                    if len(S)<2 and S:close(y['V3'][0][i],y['rot3'][0][i])
                if not kind:
                    for name in ['V4','fit']:
                        if (key,j,name)not in expected:continue
                        assert len(S)==3
                        weights=[h['rows'][i][2]for i in T]
                        e=sum(w*abs(b(i)['base']+y[name][0][q]-b(i)['deep'])for q,(w,i)in enumerate(zip(weights,T)))/sum(weights)
                        close(expected[key,j,name],e)
                        mae[name].append(e)
                    continue
                sel=focus(h,rot);check_split(h,sel)
                assert set(S+T)<=set(sel)
                limits=[0.]+[.5*(h['rows'][l][1]+h['rows'][r][0])for l,r in zip(sel,sel[1:])]+[1.]
                total=0.
                for d,i in enumerate(sel):
                    z=b(i);w=limits[d+1]-limits[d]
                    mass=h['rows'][i][1]-h['rows'][i][0]
                    total+=w*(z['via']+z['base'])
                    if i in S:
                        diff=z['deep']-z['base']
                        total+=mass*diff+(w-mass)*max(-3.,min(3.,diff))
                for name in ['V0','V4','fit']:
                    fix=sum((h['rows'][i][1]-h['rows'][i][0])*y[name][0][l]for l,i in enumerate(T))
                    group[rot,name].append(total+fix)
            for k,values in group.items():close(values[0]-values[1],sp[(key,*k)][9])
            if picks:
                if any(t for s,t in picks):
                    X=encode(picks)
                    count['feature_error']=max(count['feature_error'],match(picks,X))
                    count['feature_vectors']+=len(X)
                cold=ask(picks,True);flip=ask([[s[::-1],t]for s,t in picks],True)
                for y,c,f in zip(answers,cold,flip):
                    assert y.keys()==c.keys()
                    for name in y:
                        for v,t in zip(y[name][0],c[name][0]):close(v,t)
                        assert y[name][1]==c[name][1]
                        if name in ['V4','V3','V4D','fit','mean']:
                            assert all(abs(v-t)<1.e-4 for v,t in zip(y[name][0],f[name][0]))
                            assert y[name][1]==f[name][1]
                count['cold']+=len(picks)
    assert verified and len(mae['V4'])==830
    return dict(counts=dict(count),mae={m:mean(v)for m,v in mae.items()},n=len(orders),blind=votes['stop'])
def main():
    from fixedcx import locked
    locked()
    r=dict(membership=membership(),blind=masked())
    info(r);save('independent.json',r)
if __name__=='__main__':main()
