"""Paired natural-only boss analysis. No engine, seed selection or evaluations."""
from collections import Counter
import numpy as np
import math
def paired(u,v):
    # Direct resampling in roster order to reproduce the supplement's exact PCG64 draws.
    n=len(u)
    d=np.array(u,dtype=np.int8)-v
    rng=np.random.Generator(np.random.PCG64(20261219))
    boot=np.concatenate([d[rng.integers(n,size=(100,n))].mean(1) for _ in range(200)])
    return dict(assigned=n,complete=n,rescues=int((d>0).sum()),losses=int((d<0).sum()),
                diff_pp=float(d.mean()*100),pct=[100*sum(u)/n,100*sum(v)/n],
                bootstrap95_pp=np.percentile(100*boot,[2.5,97.5]).tolist(),constant=bool(np.all(d==d[0])))
def paired_mean(x,y,k):
    values=[(a[k],b[k]) for a,b in zip(x,y,strict=True) if a.get(k)!=None and b.get(k)!=None]
    if not values:return [0,None,None,None]
    assert all(math.isfinite(u) and math.isfinite(v) for u,v in values)
    n=len(values)
    a=sum(u for u,v in values)/n
    b=sum(v for u,v in values)/n
    return [n,a,b,a-b]
def subset(g):
    n=len(g)
    a=[x for x,y in g]
    b=[y for x,y in g]
    u=[x['win'] for x in a]
    v=[x['win'] for x in b]
    stats=paired(u,v) if n else {}
    aa,bb=sum(u),sum(v)
    both=sum(i and j for i,j in zip(u,v))
    metrics={k:paired_mean(a,b,k) for k in ('hp','cap','ratio','pot','fairy','tail','revive','finish','damage','opening')}
    x=[l for l,r in g if l['win'] and r['win']]
    y=[r for l,r in g if l['win'] and r['win']]
    for k in ['finish','spent']:metrics['wins_'+k]=paired_mean(x,y,k)
    if n:
        assert stats['rescues']==aa-both and stats['losses']==bb-both
        assert math.isclose(stats['diff_pp'],(aa-bb)*100/n,abs_tol=1e-10)
    return dict(n=n,a=aa,b=bb,both_win=both,both_loss=n-aa-bb+both,a_only=aa-both,b_only=bb-both,
                gain=aa-bb,stats=stats,metrics=metrics)
def compare_panel(data,arms,act):
    """Missing progress or outcome is unknown for this act only. Reach comes from a real entry."""
    key='clear'+str(act)
    a,b=arms
    counts=Counter()
    g=[]
    changed=[]
    different=[]
    per={}
    for row in data:
        d=row['arms']
        for t in (a,b):
            v=d.get(t) or {}
            resolved=v.get(key) in (0,1)
            e=v.get('boss',{}).get(str(act))
            if not resolved or (e is not None and e.get('win') not in (0,1)):
                counts['unknown']+=1
                break
            assert v[key]==(e['win'] if e is not None else 0)
            per[t]=e
        else:
            left,right=per[a],per[b]
            counts['resolved']+=1
            counts['aw']+=d[a][key]
            counts['bw']+=d[b][key]
            counts['ar']+=int(left is not None)
            counts['br']+=int(right is not None)
            if left is None or right is None:
                if left is None and right is None:counts['neither']+=1
                elif right is None:
                    counts['only_a']+=1
                    counts['only_a_wins']+=left['win']
                else:
                    counts['only_b']+=1
                    counts['only_b_wins']+=right['win']
                continue
            counts['both']+=1
            if any(left[k]!=right[k] for k in ('enemy','form','level')):
                different.append((left,right))
                continue
            g.append((left,right))
            delta=row['split'][arms]
            if delta is not None and delta[0]<min(left['step'],right['step']):
                changed.append((left,right))
    c={k:counts[k] for k in ('unknown','resolved','neither','both','only_a','only_a_wins','only_b','only_b_wins','aw','bw','ar','br')}
    allsame=subset(g)
    other=subset(different)
    assert len(data)==c['unknown']+c['resolved']
    assert c['resolved']==c['both']+c['neither']+c['only_a']+c['only_b']
    assert c['both']==allsame['n']+other['n']
    assert c['aw']==allsame['a']+other['a']+c['only_a_wins']
    assert c['bw']==allsame['b']+other['b']+c['only_b_wins']
    assert c['aw']-c['bw']==allsame['gain']+other['gain']+c['only_a_wins']-c['only_b_wins']
    c['only_gain']=c['only_a_wins']-c['only_b_wins']
    c['gain']=c['aw']-c['bw']
    for k in ('a','b'):
        c[k+'_win_per_arrival']=c[k+'w']/c[k+'r'] if c[k+'r'] else None
        c[k+'_win_per_start']=c[k+'w']/c['resolved'] if c['resolved'] else None
    return dict(pair=arms,act=act,assigned=len(data),progress=c,same=allsame,different=other,
                diverged=subset(changed),enemies={e:subset([(x,y) for x,y in g if x['enemy']==e]) for e in sorted({x['enemy'] for x,y in g})})
def old_comparison(panels):
    counts=Counter()
    seen=set()
    g=[]
    for p in panels:
        i,j=[p['labels'].index(k) for k in ('all','raw')]
        for s,clear,reach in zip(p['seeds'],p['clear2'],p['reach'],strict=True):
            assert s not in seen
            seen.add(s)
            a,b=clear[i],clear[j]
            if a not in (0,1) or b not in (0,1):continue
            counts['n']+=1
            counts['net']+=a-b
            assert 0<=a<=reach[i]<=1 and 0<=b<=reach[j]<=1
            if reach[i] and reach[j]:
                g.append((dict(win=a),dict(win=b)))
            elif reach[i]:
                counts['single_a']+=1
                counts['won_a']+=a
            elif reach[j]:
                counts['single_b']+=1
                counts['won_b']+=b
    b=subset(g)
    assert counts['net']==b['gain']+counts['won_a']-counts['won_b']
    return dict(counts=dict(counts),common={k:v for k,v in b.items() if k!='metrics'})
def tests():
    def entry(win,other=False):
        return dict(enemy='A',form='g' if other else 'f',level=10,step=100,win=win,hp=50,finish=18 if win else 0)
    def side(e):
        return dict(clear1=0 if e==None else e['win'],clear2=None,boss={} if e==None else {'1':e})
    def row(a,b):return dict(arms={'M':a,'L':b},split={'ML':[6,1,2]})
    hit=side(entry(1))
    loss=side(entry(0))
    absent=side(None)
    bad=side(entry(0,True))
    data=[row(hit,loss),row(hit,bad),row(absent,absent),row(hit,absent),row(absent,hit),row(hit,None)]
    r=compare_panel(data,'ML',1)
    assert r['same']['gain']==1 and r['same']['stats']['constant']
    assert r['same']['metrics']['pot']==[0,None,None,None]
    assert r['progress']['unknown']==1 and r['progress']['gain']==2 and r['different']['n']==1
    assert r['diverged']['n']==1 and compare_panel(data,'ML',2)['progress']['unknown']==6
if __name__=='__main__':tests()
